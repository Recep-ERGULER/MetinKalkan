import unittest
import logging
from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

from metinkalkan.documents.document_import import extract_document


# PDF örneklerini bellekte üret; testler dış dosyalara ve sistem fontlarına bağlı olmasın.
def pdf_bytes(pages, encrypted=False):
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=600, height=800)
        if text:
            font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                                     NameObject('/Subtype'): NameObject('/Type1'),
                                     NameObject('/BaseFont'): NameObject('/Helvetica')})
            page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
            stream = DecodedStreamObject()
            stream.set_data(f'BT /F1 12 Tf 50 700 Td ({text}) Tj ET'.encode('ascii'))
            page[NameObject('/Contents')] = writer._add_object(stream)
    if encrypted:
        writer.encrypt('test-password')
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


# Türkçe karakterleri, tablo sırasını ve üst/alt bilgi aktarımını aynı örnekle denetle.
def docx_bytes():
    document = Document()
    document.add_paragraph('Başvuran: Ayşe Şahin')
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = 'Telefon'
    table.cell(0, 1).text = '0555 123 45 67'
    document.add_paragraph('Son: deneme@example.com')
    document.sections[0].header.paragraphs[0].text = 'Üst bilgi'
    document.sections[0].footer.paragraphs[0].text = 'Alt bilgi'
    output = BytesIO()
    document.save(output)
    return output.getvalue()


class DocumentImportTests(unittest.TestCase):
    def test_docx_reads_block_inline_and_header_content_controls(self):
        doc = Document()
        doc.add_paragraph('Başlangıç')
        para = doc.add_paragraph('private@example.com')
        control = OxmlElement('w:sdt')
        content = OxmlElement('w:sdtContent')
        para._p.addprevious(control)
        control.append(content)
        content.append(para._p)
        inline = doc.add_paragraph('Telefon: ')
        run = inline.add_run('0555 123 45 67')
        inline_control = OxmlElement('w:sdt')
        inline_content = OxmlElement('w:sdtContent')
        run._r.addprevious(inline_control)
        inline_control.append(inline_content)
        inline_content.append(run._r)
        header = doc.sections[0].header.paragraphs[0]
        header.text = 'Üst bilgi içeriği'
        header_control = OxmlElement('w:sdt')
        header_content = OxmlElement('w:sdtContent')
        header._p.addprevious(header_control)
        header_control.append(header_content)
        header_content.append(header._p)
        output = BytesIO()
        doc.save(output)
        original = output.getvalue()
        result = extract_document('test.docx', original)
        self.assertIn('Başlangıç\nprivate@example.com\nTelefon: 0555 123 45 67', result)
        self.assertIn('Üst bilgi içeriği', result)
        self.assertEqual(output.getvalue(), original)

    def test_docx_revisions_are_rejected_instead_of_silently_skipped(self):
        for kind in ('ins', 'del', 'moveFrom', 'moveTo'):
            with self.subTest(kind=kind):
                doc = Document()
                doc.add_paragraph('Visible introduction')
                node = OxmlElement('w:' + kind)
                para = doc.add_paragraph('private@example.com')
                para._p.addprevious(node)
                node.append(para._p)
                output = BytesIO()
                doc.save(output)
                with self.assertRaisesRegex(ValueError, 'izlenen değişiklikler'):
                    extract_document('test.docx', output.getvalue())

    def test_invalid_pdf_does_not_log_source_bytes(self):
        stream = BytesIO()
        import io
        messages = io.StringIO()
        handler = logging.StreamHandler(messages)
        pdf_logger = logging.getLogger('pypdf')
        unrelated = logging.getLogger('metinkalkan.test')
        pdf_logger.addHandler(handler)
        unrelated.addHandler(handler)
        try:
            with self.assertRaises(ValueError):
                extract_document('bad.pdf', b'ALICE private@example.com')
            self.assertEqual(messages.getvalue(), '')
            unrelated.warning('Diğer günlükler çalışıyor')
            self.assertIn('Diğer günlükler çalışıyor', messages.getvalue())
        finally:
            pdf_logger.removeHandler(handler)
            unrelated.removeHandler(handler)

    def test_docx_keeps_paragraph_table_order_and_header_footer(self):
        text = extract_document('test.DOCX', docx_bytes())
        self.assertIn('Ayşe Şahin\nTelefon\n0555 123 45 67\nSon:', text)
        self.assertIn('Üst bilgi', text)
        self.assertIn('Alt bilgi', text)

    def test_pdf_page_order(self):
        text = extract_document('test.pdf', pdf_bytes(['a@example.com', '0555 123 45 67']))
        self.assertLess(text.index('a@example.com'), text.index('0555'))

    # Bir sayfanın okunması yeterli değildir; eksik veya şifreli belge bütünüyle reddedilmelidir.
    def test_pdf_rejects_missing_text_and_encryption(self):
        for data in (pdf_bytes(['']), pdf_bytes(['First page', '']), pdf_bytes(['Text'], True)):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                extract_document('test.pdf', data)

    def test_invalid_files_and_limits(self):
        for name, data in [('test.docx', b'broken'), ('test.pdf', b'broken'),
                           ('test.txt', b'x' * 20001), ('test.txt', b''),
                           ('test.txt', b'x' * (2 * 1024 * 1024 + 1)),
                           ('test.pdf', b'x' * (10 * 1024 * 1024 + 1)),
                           ('test.exe', b'text')]:
            with self.subTest(name=name, size=len(data)), self.assertRaises(ValueError):
                extract_document(name, data)

    # Kodlamalar farklı olsa da tespit motoruna aynı Unicode metni ve satır sonları ulaşmalıdır.
    def test_existing_txt_encodings(self):
        for encoding in ('utf-8-sig', 'cp1254', 'utf-16'):
            self.assertEqual(extract_document('test.txt', 'İsim\r\nÇağrı'.encode(encoding), encoding),
                             'İsim\nÇağrı')


if __name__ == '__main__':
    unittest.main()
