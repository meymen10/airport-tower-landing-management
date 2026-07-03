"""
app.py  –  Havalimanı Kulesi İniş Yönetim Sistemi
Streamlit arayüzü. Tek sayfa, tek pist.
"""

import os
import tempfile
import streamlit as st

import sys
sys.path.insert(0, os.path.dirname(__file__))
from airport_core import AirportSimulator, Aircraft

# ---------------------------------------------------------------------------
# Sayfa konfigürasyonu
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="İniş Yönetim Sistemi",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
CAT_COLOR = {"CRITICAL": "#FF4B4B", "MEDICAL": "#FF8C00", "SCHEDULED": "#00C2A0"}
CAT_EMOJI = {"CRITICAL": "🔴", "MEDICAL": "🟠", "SCHEDULED": "🟢"}
CAT_LABEL = {"CRITICAL": "KRİTİK YAKIT", "MEDICAL": "TIBBİ ACİL", "SCHEDULED": "NORMAL UÇUŞ"}
LOG_COLORS = {
    "system":    "#4FC3F7",
    "landing":   "#81C784",
    "tower":     "#FFD54F",
    "error":     "#942424",
    "emergency": "#FF6B6B",
}

DATA_DIR     = os.path.dirname(__file__)
CODES_PATH   = os.path.join(DATA_DIR, "flight_codes.txt")
PLANNED_PATH = os.path.join(DATA_DIR, "planned_scenario.txt")

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
body, .stApp { background-color: #0D1117; color: #E6EDF3; }

.atc-header { text-align:center; padding:10px 0 4px 0; }
.atc-header h1 { font-size:1.9rem; letter-spacing:3px; color:#58A6FF; margin:0; }
.atc-header p  { color:#8B949E; margin:0; font-size:.82rem; letter-spacing:1px; }

.stat-card { background:#161B22; border:1px solid #30363D; border-radius:10px;
             padding:14px 10px; text-align:center; }
.stat-num  { font-size:2.2rem; font-weight:700; color:#58A6FF; line-height:1; }
.stat-lbl  { font-size:.7rem; color:#8B949E; margin-top:4px; letter-spacing:.5px; }

.section-title { color:#58A6FF; font-size:.85rem; font-weight:700;
                 margin:16px 0 6px 0; letter-spacing:1.5px; text-transform:uppercase; }

.queue-card { background:#161B22; border-left:4px solid; border-radius:6px;
              padding:9px 13px; margin:5px 0; font-size:.82rem; line-height:1.5; }
.queue-rank { color:#8B949E; font-size:.75rem; }
.queue-code { font-weight:700; font-size:.92rem; }
.queue-meta { color:#8B949E; font-size:.75rem; }

.log-box { background:#0D1117; border:1px solid #21262D; border-radius:8px;
           padding:12px 16px; font-family:'Courier New',monospace; font-size:.76rem;
           max-height:280px; overflow-y:auto; width:100%; }
.log-line { padding:1.5px 0; }

div[data-testid="stButton"] button { border-radius:6px !important; font-weight:600 !important; }

.sb-section { font-size:.7rem; font-weight:700; color:#8B949E; letter-spacing:1.5px;
              text-transform:uppercase; padding:12px 0 4px 0;
              border-top:1px solid #21262D; margin-top:4px; }
.sb-section:first-of-type { border-top:none; margin-top:0; }

svg { width: 100% !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session State
# ---------------------------------------------------------------------------
def init_state():
    if "simulator" not in st.session_state:
        st.session_state.simulator = AirportSimulator(flight_codes_path=CODES_PATH)
    if "log_entries" not in st.session_state:
        st.session_state.log_entries = []
    if "uploaded_plan_path" not in st.session_state:
        st.session_state.uploaded_plan_path = None

init_state()
sim: AirportSimulator = st.session_state.simulator

# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def append_log(entries):
    for e in entries:
        st.session_state.log_entries.append(e)


def format_log_line(entry) -> str:
    color = LOG_COLORS.get(entry.entry_type, "#E6EDF3")
    return f'<div class="log-line" style="color:{color}">{entry.message}</div>'


def ac_color(ac: Aircraft) -> str:
    return CAT_COLOR.get(ac.category, "#999")


def draw_runway_svg(queue: list) -> str:
    """Pist şeridi + öncelik sırasına göre renkli uçak noktaları."""
    W, H = 1400, 220
    runway_y = 140
    n = len(queue)

    svg = [
        f'<svg width="100%" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
        f'style="background:#0D1117;border-radius:10px;border:1px solid #21262D;display:block;width:100%;">'
    ]

    # Zemin bandı
    svg.append(f'<rect x="0" y="{runway_y}" width="{W}" height="{H - runway_y}" fill="#161B22"/>')

    # Pist etiketi
    svg.append(
        f'<text x="14" y="{runway_y + 16}" fill="#555" font-size="14" '
        f'font-family="monospace" font-weight="bold">RWY 01</text>'
    )

    # Merkez noktalı çizgi
    for x in range(100, W - 60, 48):
        svg.append(f'<rect x="{x}" y="{runway_y + 12}" width="24" height="3" fill="#2D333B" rx="1.5"/>')

    # İniş yönü oku (sağdan sola)
    ay = runway_y + 12
    svg.append(
        f'<line x1="{W - 30}" y1="{ay}" x2="100" y2="{ay}" '
        f'stroke="#1C3A5E" stroke-width="2.5" stroke-dasharray="10,6"/>'
    )
    svg.append(f'<polygon points="98,{ay} 112,{ay - 7} 112,{ay + 7}" fill="#1C4080"/>')

    # Uçaklar
    max_dots = min(n, 20)
    if max_dots > 0:
        margin_l, margin_r = 120, 80
        usable  = W - margin_l - margin_r
        spacing = usable / max_dots
        dot_y   = runway_y - 50

        for i, ac in enumerate(queue[:max_dots]):
            cx    = int(margin_l + spacing * i + spacing / 2)
            color = ac_color(ac)

            # Bağlantı çizgisi
            svg.append(
                f'<line x1="{cx}" y1="{dot_y + 28}" x2="{cx}" y2="{runway_y}" '
                f'stroke="{color}" stroke-width="2" opacity="0.2" stroke-dasharray="5,3"/>'
            )
            # Gölge
            svg.append(f'<circle cx="{cx}" cy="{dot_y + 4}" r="20" fill="#000" opacity="0.25"/>')
            # Ana daire
            svg.append(f'<circle cx="{cx}" cy="{dot_y}" r="20" fill="{color}" opacity="0.88"/>')
            # Sıra numarası
            svg.append(
                f'<text x="{cx}" y="{dot_y + 6}" text-anchor="middle" '
                f'font-size="13" fill="white" font-weight="bold" font-family="monospace">'
                f'{i + 1}</text>'
            )
            # Uçuş kodu
            svg.append(
                f'<text x="{cx}" y="{dot_y + 42}" text-anchor="middle" '
                f'font-size="11" fill="#8B949E" font-family="monospace">'
                f'{ac.flight_code[:6]}</text>'
            )

    if n > max_dots:
        svg.append(
            f'<text x="{W - 20}" y="{runway_y - 40}" text-anchor="end" '
            f'font-size="12" fill="#8B949E">+{n - max_dots} daha</text>'
        )

    if n == 0:
        svg.append(
            f'<text x="{W // 2}" y="{runway_y - 40}" text-anchor="middle" '
            f'font-size="14" fill="#3D444D" font-family="monospace">— KUYRUK BOŞ —</text>'
        )

    svg.append('</svg>')
    return "".join(svg)


# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------
st.markdown("""
<div class="atc-header">
  <h1>KULE KONTROL SİSTEMİ</h1>
  <p>İniş Öncelik Yönetim Düzeni</p>
</div>
""", unsafe_allow_html=True)
st.divider()

# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------
with st.sidebar:

    # ── Rastgele Mod ─────────────────────────────────────────────────────────
    st.markdown('<div class="sb-section"> Rastgele Uçak Ekle</div>', unsafe_allow_html=True)

    rnd_count = st.number_input("Uçak sayısı", 1, 20, 3, key="rnd_count")
    if st.button("➕ Rastgele Ekle", use_container_width=True, key="btn_rnd"):
        for _ in range(int(rnd_count)):
            append_log(sim.add_random_aircraft())
        st.rerun()

    # ── Manuel Mod ───────────────────────────────────────────────────────────
    st.markdown('<div class="sb-section"> Manuel Uçak Ekle</div>', unsafe_allow_html=True)

    m_code = st.text_input("Uçuş Kodu", "TK999", key="m_code")
    m_cat  = st.radio(
        "Kategori",
        ["SCHEDULED", "MEDICAL", "CRITICAL"],
        horizontal=True,
        key="m_cat",
        format_func=lambda x: {
            "SCHEDULED": "🟢 Normal",
            "MEDICAL":   "🟠 Tıbbi",
            "CRITICAL":  "🔴 Kritik",
        }[x]
    )
    m_air = st.slider("Havada kalma (dk)", 1, 300, 60, key="m_air")

    priority_score = (
        100.0 if m_cat == "CRITICAL" else
        80.0  if m_cat == "MEDICAL"  else
        m_air * 0.5
    )
    st.caption(f"Öncelik Skoru: **{priority_score:.1f}**")

    if st.button(" Uçağı Kuyruğa Al", use_container_width=True, key="btn_man", type="primary"):
        if m_code.strip():
            append_log(sim.add_aircraft_manual(m_code.strip().upper(), m_cat, int(m_air)))
            st.rerun()

    # ── Planlı Senaryo ───────────────────────────────────────────────────────
    st.markdown('<div class="sb-section"> Planlı Senaryo EKle</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Özel senaryo yükle (.txt)",
        type="txt",
        key="file_uploader",
        help="Format: UCUS_KODU,KATEGORI,HAVADA_KALMA_DK  (# ile yorum satırı)"
    )
    if uploaded is not None:
        tmp = os.path.join(tempfile.gettempdir(), "uploaded_scenario.txt")
        with open(tmp, "wb") as f:
            f.write(uploaded.read())
        st.session_state.uploaded_plan_path = tmp
        st.success(f" '{uploaded.name}' yüklendi")

    active_plan = st.session_state.uploaded_plan_path or PLANNED_PATH
    plan_label  = "Yüklenen dosya" if st.session_state.uploaded_plan_path else "Örnek senaryo"
    st.caption(f"Aktif: {plan_label}")

    plan_col1, plan_col2 = st.columns(2)
    with plan_col1:
        if st.button(" Yükle & Kuyruğa Al", use_container_width=True, key="btn_plan"):
            append_log(sim.load_planned_and_enqueue(active_plan))
            st.rerun()
    with plan_col2:
        if st.session_state.uploaded_plan_path:
            if st.button(" Temizle", use_container_width=True, key="btn_clear_upload"):
                st.session_state.uploaded_plan_path = None
                st.rerun()

    with st.expander(" Senaryo dosyasını görüntüle"):
        try:
            with open(active_plan, "r", encoding="utf-8") as f:
                st.code(f.read(), language="text")
        except Exception:
            st.error("Dosya okunamadı.")

    # ── Sıfırla ──────────────────────────────────────────────────────────────
    st.markdown('<div class="sb-section"> Sistem</div>', unsafe_allow_html=True)
    if st.button(" Sistemi Sıfırla", use_container_width=True, key="btn_reset", type="secondary"):
        st.session_state.log_entries = []
        st.session_state.uploaded_plan_path = None
        sim.reset()
        st.rerun()

# ---------------------------------------------------------------------------
# ANA İÇERİK — İstatistik kartları
# ---------------------------------------------------------------------------
stats = sim.get_stats()

s_col1, s_col2, s_col3 = st.columns(3)
for col, (num, lbl) in zip(
    [s_col1, s_col2, s_col3],
    [
        (stats["queued"], "KUYRUKTA"),
        (stats["landed"], "İNİŞ YAPTI"),
        (stats["total"],  "TOPLAM TALEP"),
    ]
):
    with col:
        st.markdown(
            f'<div class="stat-card"><div class="stat-num">{num}</div>'
            f'<div class="stat-lbl">{lbl}</div></div>',
            unsafe_allow_html=True
        )

st.divider()

# ---------------------------------------------------------------------------
# Pist paneli
# ---------------------------------------------------------------------------
queue = sim.get_queue_snapshot()
n     = len(queue)

st.markdown(
    f'<div class="section-title"> Pist — {n} Uçak Kuyrukta</div>',
    unsafe_allow_html=True
)

# Pist SVG
st.markdown(draw_runway_svg(queue), unsafe_allow_html=True)

# Renk lejandı
legend_html = "  ".join(
    f'<span style="color:{CAT_COLOR[k]};font-size:.75rem">● {CAT_LABEL[k]}</span>'
    for k in ["CRITICAL", "MEDICAL", "SCHEDULED"]
)
st.markdown(f'<div style="margin:6px 0 12px 0">{legend_html}</div>', unsafe_allow_html=True)

# İniş butonları
btn_col1, btn_col2 = st.columns(2)
with btn_col1:
    if st.button(
        " Sonraki Uçağı İndir",
        key="land_normal",
        use_container_width=True,
        type="primary",
        disabled=(n == 0),
    ):
        append_log(sim.land_next())
        st.rerun()

with btn_col2:
    if st.button(
        " ACİL İniş",
        key="land_emergency",
        use_container_width=True,
        disabled=(n == 0),
    ):
        append_log(sim.emergency_land())
        st.rerun()

# Acil iniş açıklaması
st.caption(
    "**Acil İniş**: CRITICAL uçaklar ilk, CRITICAL yoksa MEDICAL, "
    "ikisi de yoksa en yüksek puanlı uçak."
)

# Kuyruk listesi
if queue:
    st.markdown('<div class="section-title"> Sıradaki Uçaklar</div>', unsafe_allow_html=True)
    for rank, ac in enumerate(queue):
        border = ac_color(ac)
        st.markdown(
            f'<div class="queue-card" style="border-color:{border}">'
            f'<span class="queue-rank">#{rank + 1} &nbsp;</span>'
            f'{CAT_EMOJI[ac.category]} '
            f'<span class="queue-code">{ac.flight_code}</span>'
            f'<span class="queue-meta"> · {ac.category}'
            f' · ⏱ {ac.airborne_minutes}dk'
            f' ·  {ac.priority_score:.1f}p</span>'
            f'</div>',
            unsafe_allow_html=True
        )
else:
    st.info("Kuyruk boş — sol menüden uçak ekleyin.")

st.divider()

# ---------------------------------------------------------------------------
# Log paneli
# ---------------------------------------------------------------------------
st.markdown('<div class="section-title"> Kule Mesaj Logu</div>', unsafe_allow_html=True)

log_entries = st.session_state.log_entries
if log_entries:
    lines = "".join(format_log_line(e) for e in reversed(log_entries[-80:]))
    st.markdown(f'<div class="log-box">{lines}</div>', unsafe_allow_html=True)
else:
    st.markdown(
        '<div class="log-box"><span style="color:#3D444D">— Henüz mesaj yok —</span></div>',
        unsafe_allow_html=True
    )

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.divider()
st.markdown(
    '<p style="text-align:center;color:#3D3D3D;font-size:.72rem;letter-spacing:.5px">'
    'BLM5226 · Veri Yapıları ve Algoritma Tasarımı · 2025-2026 Bahar · '
    'Sıfırdan gerçeklenmiş Max-Heap tabanlı Öncelikli Kuyruk</p>',
    unsafe_allow_html=True
)
