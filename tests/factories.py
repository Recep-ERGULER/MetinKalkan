"""Testlerde kullanılan bellek içi belge üreticileri."""

from io import BytesIO

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


# PDF örneklerini bellekte üret; testler dış dosyalara ve sistem fontlarına bağlı olmasın.
def pdf_bytes(pages, encrypted=False):
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=600, height=800)
        if text:
            font = DictionaryObject(
                {
                    NameObject('/Type'): NameObject('/Font'),
                    NameObject('/Subtype'): NameObject('/Type1'),
                    NameObject('/BaseFont'): NameObject('/Helvetica'),
                }
            )
            page[NameObject('/Resources')] = DictionaryObject(
                {NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})}
            )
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
