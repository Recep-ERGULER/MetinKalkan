import html
import re
import sys
import time
from pathlib import Path
from uuid import uuid4

import streamlit as st

# Streamlit bu dosyayı paket olarak değil betik olarak çalıştırır; paket
# içe aktarımlarının bulunabilmesi için src/ klasörü arama yoluna eklenir.
_SRC_DIR = str(Path(__file__).resolve().parents[1])
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from metinkalkan.detection.detector import Entity, LABELS, MASK_LABELS, mask, numbered_person_labels  # noqa: E402
from metinkalkan.detection.ner_model import load_ner, predict  # noqa: E402
from metinkalkan.detection.person_guard import detect_entities  # noqa: E402
from metinkalkan.documents.document_import import extract_document  # noqa: E402


st.set_page_config(
    page_title="MetinKalkan",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ MetinKalkan")
st.caption(
    "Kişisel bilgileri tespit et, sonucu incele "
    "ve paylaşmadan önce düzelt."
)


# Modeli her arayüz etkileşiminde yeniden yüklemek yerine süreç boyunca paylaş.
@st.cache_resource(show_spinner=False)
def cached_ner():
    return load_ner()


# Callback'ler, sonuç kaldırıldıktan sonra ekranda kalan eski bir widget'tan da
# tetiklenebilir (ör. analiz sürerken). Bu durumda hiçbir şey yapma.
def current_result():
    return st.session_state.get("result")


# Vurgu panelinde metni birebir göster: HTML karakterlerini kaçır, satır sonlarını
# <br> yap. Böylece Markdown ayrıştırıcısı kullanıcı metnine hiç ulaşmaz.
def html_text(value):
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return html.escape(value).replace("\n", "<br>")


# Serbest metin düzenlemeleri bırakıldığında son maskeleme seçimlerini esas al.
def reset_reviewed_output():
    result = current_result()
    if result is None:
        return
    st.session_state.reviewed_output = result.get('selection_masked', result['masked'])


# Alanın konumunu anahtara dahil ederek silinen satırların diğer seçimleri kaydırmasını önle.
def mask_choice_key(result, entity):
    return f"mask_choice_{result['id']}_span_{entity.start}_{entity.end}_{entity.label}"


def save_mask_history(changed_key=None):
    result = current_result()
    if result is None:
        return
    choices = {mask_choice_key(result, entity): st.session_state.get(
        mask_choice_key(result, entity), True) for entity in result["entities"]}
    numbered_key = f"numbered_people_{result['id']}"
    numbered = st.session_state.get(numbered_key, False)
    # Widget callback'i yeni değeri görür; geçmişe eski değer yazılır.
    if changed_key == numbered_key:
        numbered = not numbered
    elif changed_key in choices:
        choices[changed_key] = not choices[changed_key]
    baseline = result.get("selection_masked", result["masked"])
    # Geri alma kaydı, alanları ve seçimleri aynı çıktıya dönebilecek şekilde birlikte tutar.
    snapshot = {
        "entities": list(result["entities"]), "choices": choices,
        "numbered": numbered, "aliases": dict(result.get("person_aliases", {})),
        "output": baseline,
    }
    history = result.setdefault("mask_history", [])
    history.append(snapshot)
    # Oturum belleğinin sınırsız büyümemesi için yalnızca son 20 işlemi sakla.
    del history[:-20]


# Elle yazılmış çıktının bir seçim geçmişi kaydıyla ezilmesini önle.
def undo_mask_action():
    result = current_result()
    if result is None:
        return
    baseline = result.get("selection_masked", result["masked"])
    if st.session_state.get("reviewed_output", baseline) != baseline:
        return
    history = result.get("mask_history", [])
    if not history:
        return
    # Callback arayüzden önce çalışır; widget durumları yeni çizimden önce geri yüklenir.
    previous = history.pop()
    for entity in result["entities"]:
        st.session_state.pop(mask_choice_key(result, entity), None)
    result["entities"] = previous["entities"]
    result["person_aliases"] = previous["aliases"]
    result["selection_masked"] = previous["output"]
    st.session_state.reviewed_output = previous["output"]
    st.session_state[f"numbered_people_{result['id']}"] = previous["numbered"]
    for key, value in previous["choices"].items():
        st.session_state[key] = value


# Silme yalnızca kullanıcı tarafından eklenen alanlara uygulanır; otomatik tespit korunur.
def remove_manual_entity(entity):
    result = current_result()
    if result is None:
        return
    baseline = result.get("selection_masked", result["masked"])
    if st.session_state.get("reviewed_output", baseline) != baseline:
        return
    if entity.source == "Kullanıcı seçimi" and entity in result["entities"]:
        save_mask_history()
        result["entities"].remove(entity)
        st.session_state.pop(mask_choice_key(result, entity), None)


# Toplu seçim kaldırmayı tek geçmiş kaydıyla sakla; alanları listeden silme.
def clear_mask_choices():
    result = current_result()
    if result is None:
        return
    baseline = result.get('selection_masked', result['masked'])
    if st.session_state.get('reviewed_output', baseline) != baseline:
        return
    save_mask_history()
    for entity in result['entities']:
        st.session_state[mask_choice_key(result, entity)] = False


with st.sidebar:
    mode = st.radio(
        "Çalışma modu",
        ["Hibrit", "Yalnızca kurallar"],
    )

    hybrid = mode == "Hibrit"

    options = (
        list(LABELS)
        if hybrid
        else [key for key in LABELS if key != "PERSON"]
    )

    selected = st.multiselect(
        "Aranacak bilgi türleri",
        options,
        default=options,
        format_func=lambda key: LABELS[key],
        key=f"types_{hybrid}",
    )

    protective = st.toggle(
        "Şüpheli kimlik ve IBAN adaylarını da maskele",
        value=True,
    )

    threshold = st.slider(
        "Kişi adı modeli eşik puanı",
        0.05,
        0.95,
        0.50,
        0.05,
        disabled=not hybrid,
    )

    st.caption(
        "Eşik yalnızca model tahminlerine uygulanır; "
        "bağlam kurallarına uygulanmaz."
    )

    st.caption(
        "Bu sürüm kişi, Türkiye telefonu, e-posta, "
        "TC kimlik ve TR IBAN arar. "
        "Adres, URL ve IP tespiti dahil değildir."
    )

    if st.button("Metni ve sonucu temizle"):
        for key in ("text", "result", "reviewed_output"):
            st.session_state.pop(key, None)

        upload_generation = st.session_state.get("upload_generation", 0)
        st.session_state.pop(f"txt_upload_{upload_generation}", None)
        st.session_state.upload_generation = upload_generation + 1

        st.rerun()


if "text" not in st.session_state:
    st.session_state.text = ""

with st.expander("TXT, DOCX veya PDF dosyasından metin yükle", expanded=True):
    uploaded = st.file_uploader(
        "Belge seç",
        type=["txt", "docx", "pdf"],
        key=f"txt_upload_{st.session_state.get('upload_generation', 0)}",
    )

    encoding = st.selectbox(
        "TXT dosyasının karakter kodlaması",
        ["utf-8-sig", "cp1254", "utf-16"],
        format_func=lambda value: {
            "utf-8-sig": "UTF-8 (önerilen)",
            "cp1254": "Windows Türkçe (eski TXT dosyaları)",
            "utf-16": "UTF-16",
        }[value],
        disabled=uploaded is not None and not uploaded.name.lower().endswith('.txt'),
    )

    st.caption(
        "TXT en fazla 2 MB; DOCX/PDF en fazla 10 MB. Metin sınırı 20.000 karakterdir. "
        "PDF en fazla 100 sayfa olabilir. Belgenin metni aktarılır; biçimi korunmaz, çıktı TXT olur. "
        "Görsellerdeki yazılar ve taranmış PDF'ler için OCR desteği yoktur."
    )

    if st.button(
        "Dosyadaki metni aktar",
        disabled=uploaded is None,
    ):
        try:
            # Okuma ve doğrulama tamamlanmadan mevcut metni veya sonucu değiştirme.
            imported = extract_document(uploaded.name, uploaded.getvalue(), encoding)

            st.session_state.text = imported
            st.session_state.pop("result", None)
            st.session_state.pop("reviewed_output", None)

            st.success(
                f"{len(imported):,} karakter aktarıldı. "
                "Aşağıdan analizi başlatabilirsiniz."
            )

        except UnicodeError:
            st.error(
                "Dosya seçilen kodlamayla okunamadı. "
                "Farklı kodlama seçip tekrar aktarın."
            )

        except ValueError as error:
            st.error(str(error))

if st.button("Kurmaca örneği yükle"):
    st.session_state.text = (
        "Ben Ahmet Yılmaz. "
        "Bana 0555 123 45 67 numarasından ulaşabilirsiniz.\n"
        "E-posta: ahmet@example.com\n"
        "TC: 1234567\n"
        "IBAN: TR00 0000 00"
    )

text = st.text_area(
    "Kontrol edilecek metin",
    key="text",
    height=200,
    max_chars=20000,
)

if not hybrid:
    st.info(
        "Yalnızca kurallar modunda kişi adları aranmaz."
    )

request_key = (
    text,
    mode,
    tuple(selected),
    protective,
    threshold,
)

# Girdi veya ayarlar değişince eski sonucu kaldır.
if (
    "result" in st.session_state
    and st.session_state.result["key"] != request_key
):
    st.session_state.pop("result", None)
    st.session_state.pop("reviewed_output", None)


if st.button(
    "Bilgileri tespit et ve maskele",
    type="primary",
):
    st.session_state.pop("result", None)
    st.session_state.pop("reviewed_output", None)

    if not text.strip():
        st.warning("Önce metin girin.")

    elif not selected:
        st.warning("En az bir bilgi türü seçin.")

    else:
        started = time.perf_counter()

        try:
            raw = None
            if hybrid and "PERSON" in selected:
                with st.spinner("Kişi adları inceleniyor…"):
                    raw = predict(cached_ner(), text)

            entities, audit = detect_entities(
                text,
                predictions=raw,
                threshold=threshold,
                protective=protective,
                selected=selected,
            )

            st.session_state.result = {
                "id": uuid4().hex,
                "key": request_key,
                "entities": entities,
                "audit": audit,
                "masked": mask(text, entities),
                "elapsed": time.perf_counter() - started,
            }

        except Exception as error:
            st.error(
                "Analiz tamamlanamadı. "
                "Hatanın ayrıntısını aşağıdan inceleyin."
            )

            with st.expander(
                "Teknik hata ayrıntısı",
                expanded=True,
            ):
                st.code(
                    f"{type(error).__name__}: {error}"
                )


if "result" in st.session_state:
    result = st.session_state.result
    # Açık oturumdaki eski analizler de yeni seçim arayüzünü kullanabilsin.
    if "id" not in result:
        result["id"] = uuid4().hex
    entities = result["entities"]
    # Liste daralınca başka bir satırın seçimi kaymasın. Açık oturumlardaki
    # eski sıra numaralı seçimleri de bir kez yeni anahtarlara taşı.
    if not result.get("stable_choices"):
        for index, entity in enumerate(entities):
            st.session_state[mask_choice_key(result, entity)] = st.session_state.get(
                f"mask_choice_{result['id']}_{index}", True,
            )
        result["stable_choices"] = True

    baseline = result.get("selection_masked", result["masked"])
    # Kilit durumu, model çıktısına değil en son seçimlerden üretilen metne göre belirlenir.
    manually_edited = st.session_state.get("reviewed_output", baseline) != baseline

    # Biçim değişiklikleri modeli tekrar çalıştırmaz; aynı tespitlerden yeni çıktı üretilir.
    numbered_people = st.toggle(
        "Kişileri numaralandır", key=f"numbered_people_{result['id']}",
        disabled=manually_edited,
        on_change=save_mask_history, args=(f"numbered_people_{result['id']}",),
        help="Aynı ad metni aynı etiketi alır. Kısa adlar tam adlarla otomatik eşleştirilmez.",
    )
    if numbered_people:
        st.caption("Aynı yazılan adlar aynı numarayı alır; bu, aynı kişi olduklarını doğrulamaz. "
                   "Örneğin Ahmet ve Ahmet Yılmaz ayrı etiketlenir.")

    st.button("Son işlemi geri al", on_click=undo_mask_action,
              disabled=manually_edited or not result.get("mask_history"),
              help="Son 20 maskeleme işlemi geri alınabilir. Yeni analiz geçmişi temizler.")

    if manually_edited:
        st.info("Elle yaptığınız düzeltmeleri korumak için maskeleme seçimleri kilitli. "
                "Seçimleri değiştirmek için otomatik çıktıya dönebilirsiniz.")
        st.button("Elle düzeltmeleri sıfırla ve seçimlere dön",
                  on_click=reset_reviewed_output)

    if entities:
        st.subheader("Hangi alanlar maskelensin?")
        st.button("Tüm seçimleri kaldır", on_click=clear_mask_choices,
                  disabled=manually_edited or not any(st.session_state.get(mask_choice_key(result, e), True) for e in entities),
                  help="Bütün alanları görünür yapar. Son işlemi geri al ile seçimleri geri getirebilirsiniz.")
        st.caption("Her seçim yalnızca ilgili konumdaki tespiti etkiler. "
                   "Seçimini kaldırdığınız bilgi çıktıda açık olarak kalır.")
        active_entities = []
        with st.container(height=240):
            for index, entity in enumerate(entities):
                choice, value = st.columns([1, 2])
                with choice:
                    choice_key = mask_choice_key(result, entity)
                    if choice_key not in st.session_state:
                        st.session_state[choice_key] = True
                    enabled = st.checkbox(
                        f"{index + 1}. {MASK_LABELS[entity.label]} — Maskele",
                        key=choice_key,
                        disabled=manually_edited,
                        on_change=save_mask_history, args=(choice_key,),
                        help=f"{entity.source} · Karakter aralığı: {entity.start}–{entity.end}",
                    )
                with value:
                    st.text(text[entity.start:entity.end])
                if enabled:
                    active_entities.append(entity)
    else:
        active_entities = []

    active_entities.sort(key=lambda entity: entity.start)
    aliases = None
    if numbered_people:
        aliases = numbered_person_labels(text, entities, result.get("person_aliases"))
        result["person_aliases"] = aliases
    selection_masked = mask(text, active_entities, aliases)
    # Otomatik çıktı yalnızca kullanıcı sağdaki metni elle değiştirmemişse yenilenir.
    if selection_masked != baseline and not manually_edited:
        st.session_state.reviewed_output = selection_masked
    result["selection_masked"] = selection_masked

    st.caption(
        f"{len(entities)} alan listeleniyor · {len(active_entities)} alan maskeleniyor · "
        f"{result['elapsed']:.2f} saniye"
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Seçili tespitler")

        chunks = []
        last = 0

        for entity in active_entities:
            chunks.append(
                html_text(text[last:entity.start])
            )

            chunks.append(
                "<mark>"
                + html_text(text[entity.start:entity.end])
                + "</mark>"
            )

            last = entity.end

        chunks.append(html_text(text[last:]))

        # Tek satırlık HTML bloğu: boş satır bloğu bitirip kalan metnin
        # Markdown olarak yorumlanmasına (başlık, italik, bağlantı) yol açmasın.
        st.markdown(
            '<div style="height: 520px; overflow-y: auto; white-space: pre-wrap; '
            'overflow-wrap: anywhere; border: 1px solid #80808060; border-radius: 8px; '
            'padding: 16px; box-sizing: border-box; line-height: 1.7;">'
            + "".join(chunks)
            + "</div>",
            unsafe_allow_html=True,
        )

        st.markdown('<div style="height: 16px;"></div>', unsafe_allow_html=True)

        with st.expander("Kaçırılan bilgiyi elle maskele", expanded=True):
            st.caption("İfade ekleyebilir, elle eklediğiniz alanları bu bölümün altındaki "
                       "Kaldır düğmeleriyle silebilirsiniz.")
            phrase = st.text_input(
                "Gizlenecek ifade", key=f"manual_phrase_{result['id']}",
                disabled=manually_edited,
                help="Orijinal metinden aynen kopyalayın. Büyük/küçük harfler dikkate alınır.",
            )
            label = st.selectbox(
                "Bilgi türü", list(MASK_LABELS), format_func=lambda value: MASK_LABELS[value],
                key=f"manual_label_{result['id']}", disabled=manually_edited,
            )
            # Girilen ifadeyi regex olarak yorumlama; + ve parantez gibi karakterleri aynen ara.
            matches = [match.start() for match in re.finditer(re.escape(phrase), text)] if phrase.strip() else []
            available = [start for start in matches if not any(
                start < entity.end and start + len(phrase) > entity.start for entity in entities
            )]
            if phrase.strip() and not matches:
                st.info("Bu ifade orijinal metinde bulunamadı.")
            elif len(available) < len(matches):
                st.caption("Mevcut alanlarla çakışan eşleşmeler listelenmez. "
                           "Bu alanlar için mevcut Maskele seçimini kullanın.")

            def occurrence_label(start):
                line = text.count('\n', 0, start) + 1
                context = text[max(0, start - 25):start + len(phrase) + 25].replace('\n', ' ')
                return f"Satır {line}, konum {start + 1}: …{context}…"

            chosen = st.multiselect(
                "Gizlenecek konumlar", available, format_func=occurrence_label,
                key=f"manual_positions_{result['id']}_{phrase}",
                disabled=manually_edited,
                help="Bir veya birden fazla eşleşme seçebilirsiniz. Yalnızca seçtikleriniz gizlenir.",
            )
            if st.button("Seçilen alanları maskele", disabled=manually_edited or not chosen):
                save_mask_history()
                entities.extend(Entity(start, start + len(phrase), label,
                                       "Kullanıcı seçimi", "Kullanıcı tarafından elle eklendi")
                                for start in chosen if start in available)
                # Listeyi aynı konumların tekrar eklenemeyeceği şekilde yeniden göster.
                st.rerun()

            st.markdown("**Elle eklenen alanlar**")
            manual_entities = [entity for entity in entities if entity.source == "Kullanıcı seçimi"]
            if not manual_entities:
                st.caption("Henüz elle eklenen alan yok.")
            for entity in manual_entities:
                value, action = st.columns([3, 1])
                with value:
                    st.text(text[entity.start:entity.end])
                    line = text.count('\n', 0, entity.start) + 1
                    st.caption(f"{MASK_LABELS[entity.label]} · Satır {line}, konum {entity.start + 1}")
                with action:
                    st.button("Kaldır", key=f"remove_{mask_choice_key(result, entity)}",
                              help="Bu elle eklenen alanı siler ve özgün metni görünür yapar.",
                              disabled=manually_edited,
                              on_click=remove_manual_entity, args=(entity,))

    with right:
        st.subheader("Son kontrol ve düzeltme")

        if "reviewed_output" not in st.session_state:
            st.session_state.reviewed_output = selection_masked
        reviewed = st.text_area(
            "Paylaşılacak metin",
            key="reviewed_output",
            height=520,
            label_visibility="collapsed",
        )

        st.caption(
            "Bu kutudaki metni düzenleyebilirsin. "
            "İndirilen TXT dosyası, yaptığın "
            "düzeltmeleri de içerir."
        )

        st.download_button(
            "📥 Maskelenmiş metni TXT olarak indir",
            data=reviewed.encode("utf-8-sig"),
            file_name="maskelenmis_metin.txt",
            mime="text/plain; charset=utf-8",
        )

    st.warning(
        "Tespit sayısı doğruluk ölçüsü değildir. "
        "Paylaşmadan önce metni kontrol edin; "
        "bağlam kuralları ve model kişisel bilgileri kaçırabilir."
    )

    with st.expander("Tespit ayrıntıları"):
        st.dataframe(
            [
                {
                    "Tür": MASK_LABELS[entity.label],
                    "Başlangıç": entity.start,
                    "Bitiş": entity.end,
                    "Yöntem": entity.source,
                    "Puan": entity.score,
                    "Açıklama": entity.note,
                }
                for entity in entities
            ]
        )

    with st.expander(
        "Kişi modeli: ham tahmin ve son karar"
    ):
        if result["audit"]:
            st.dataframe(result["audit"])

        else:
            st.info(
                "Gösterilecek ham kişi tahmini yok. "
                "Bağlam kuralları yine de isim bulabilir."
            )

    st.caption(
        "Soldaki işaretler maskelemek için seçtiğiniz tespitleri gösterir; "
        "sağdaki elle yapılan düzeltmeler işaretleri değiştirmez. "
        "İndirilen dosya sağdaki metindir."
    )
