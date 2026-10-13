import html
import time

import streamlit as st

from detector import LABELS, detect_rules, resolve, mask
from ner_model import load_ner, predict
from person_guard import detect_people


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


@st.cache_resource(show_spinner=False)
def cached_ner():
    return load_ner()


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

        st.rerun()


if "text" not in st.session_state:
    st.session_state.text = ""

with st.expander("TXT dosyasından metin yükle", expanded=True):
    uploaded = st.file_uploader(
        "Metin dosyası seç",
        type=["txt"],
    )

    encoding = st.selectbox(
        "Dosyanın karakter kodlaması",
        ["utf-8-sig", "cp1254", "utf-16"],
        format_func=lambda value: {
            "utf-8-sig": "UTF-8 (önerilen)",
            "cp1254": "Windows Türkçe (eski TXT dosyaları)",
            "utf-16": "UTF-16",
        }[value],
    )

    st.caption(
        "En fazla 2 MB ve 20.000 karakter. "
        "Dosya aktarılınca aşağıdaki metnin yerini alır."
    )

    if st.button(
        "Dosyadaki metni aktar",
        disabled=uploaded is None,
    ):
        try:
            if uploaded.size > 2 * 1024 * 1024:
                raise ValueError(
                    "Dosya 2 MB sınırını aşıyor."
                )

            imported = uploaded.getvalue().decode(encoding)

            imported = (
                imported
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )

            if "\x00" in imported:
                raise ValueError(
                    "Dosya metin olarak okunamadı. "
                    "Karakter kodlamasını kontrol edin."
                )

            if not imported.strip():
                raise ValueError(
                    "Dosyada okunabilir metin yok."
                )

            if len(imported) > 20000:
                raise ValueError(
                    "Dosya 20.000 karakteri aşıyor. "
                    "Daha küçük parçalara ayırın; "
                    "metin kesilmedi."
                )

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
            # Kişi adlarını yeni katman yönetecek.
            found = [
                entity
                for entity in detect_rules(text, protective)
                if entity.label != "PERSON"
            ]

            audit = []

            if hybrid and "PERSON" in selected:
                with st.spinner("Kişi adları inceleniyor…"):
                    raw = predict(cached_ner(), text)

                    people, audit = detect_people(
                        text,
                        raw,
                        threshold,
                    )

                    found.extend(people)

            entities = resolve(
                found,
                len(text),
                selected,
            )

            st.session_state.result = {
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
    entities = result["entities"]

    st.caption(
        f"{len(entities)} alan tespit edildi · "
        f"{result['elapsed']:.2f} saniye"
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Otomatik tespitler")

        chunks = []
        last = 0

        for entity in entities:
            chunks.append(
                html.escape(text[last:entity.start])
            )

            chunks.append(
                "<mark>"
                + html.escape(text[entity.start:entity.end])
                + "</mark>"
            )

            last = entity.end

        chunks.append(html.escape(text[last:]))

        st.markdown(
            """
            <div style="
                height: 520px;
                overflow-y: auto;
                white-space: pre-wrap;
                overflow-wrap: anywhere;
                border: 1px solid #80808060;
                border-radius: 8px;
                padding: 16px;
                box-sizing: border-box;
                line-height: 1.7;
            ">
            """
            + "".join(chunks)
            + "</div>",
            unsafe_allow_html=True,
        )

    with right:
        st.subheader("Son kontrol ve düzeltme")

        reviewed = st.text_area(
            "Paylaşılacak metin",
            value=result["masked"],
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
                    "Tür": LABELS[entity.label],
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
        "Soldaki işaretler otomatik tespitleri gösterir; "
        "sağdaki elle yapılan düzeltmeler işaretleri değiştirmez. "
        "İndirilen dosya sağdaki metindir."
    )