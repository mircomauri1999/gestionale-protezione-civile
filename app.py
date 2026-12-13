import streamlit as st
from supabase import create_client, Client
import pandas as pd
from datetime import datetime, date
from mascotte import mostra_mascotte_assistente

st.set_page_config(
    page_title="Protezione Civile - Gestionale",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Crea un client isolato per la sessione corrente (evita conflitti tra utenti diversi)
if "supabase_client" not in st.session_state:
    st.session_state.supabase_client = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

supabase: Client = st.session_state.supabase_client

if "user" not in st.session_state:
    st.session_state.user = None
if "profilo" not in st.session_state:
    st.session_state.profilo = None

def calcola_stato_scadenza(data_str):
    if not data_str:
        return "Non impostata"
    giorni = (datetime.strptime(data_str, "%Y-%m-%d").date() - date.today()).days
    if giorni < 0:
        return f"🔴 SCADUTA ({data_str})"
    elif giorni <= 30:
        return f"🟠 Tra {giorni} gg ({data_str})"
    return f"🟢 Valida ({data_str})"

def genera_pdf_missione(m_ev, gruppo_nome, mappa_volontari, lista_volontari_completa):
    from fpdf import FPDF

    class PDF(FPDF):
        def header(self):
            # Intestazione istituzionale Blu e Gialla
            self.set_fill_color(30, 58, 138)
            self.rect(0, 0, 210, 26, 'F')
            self.set_fill_color(250, 204, 21)
            self.rect(0, 26, 210, 2, 'F')

            self.set_y(7)
            self.set_font("helvetica", "B", 14)
            self.set_text_color(250, 204, 21)
            self.cell(0, 6, f"PROTEZIONE CIVILE - GRUPPO DI {gruppo_nome.upper()}", align="C", ln=True)
            self.set_font("helvetica", "", 9)
            self.set_text_color(255, 255, 255)
            self.cell(0, 6, "RAPPORTO DI INTERVENTO E REGISTRO PRESENZE OPERATIVE", align="C", ln=True)
            self.ln(10)

        def footer(self):
            self.set_y(-15)
            self.set_font("helvetica", "I", 8)
            self.set_text_color(120, 120, 120)
            self.cell(0, 10, f"Documento generato dal Gestionale Protezione Civile ({gruppo_nome}) - Pagina {self.page_no()}", align="C")

    def pulisci_testo(txt):
        if not txt:
            return "-"
        return str(txt).encode("latin-1", "replace").decode("latin-1")

    pdf = PDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=20)

    cat = m_ev.get("categoria_missione") or "Istantanea"
    num_str = f"N. {m_ev['numero_missione']} - " if cat == "Programmata" and m_ev.get("numero_missione") else ""
    stato_str = "CHIUSO" if cat == "Istantanea" else (m_ev.get("stato_missione") or "DA FARE").upper()

    # Titolo Missione
    pdf.set_font("helvetica", "B", 13)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 8, pulisci_testo(f"[{cat.upper()}] {num_str}{m_ev['titolo']}"), ln=True)
    pdf.ln(2)

    # Riquadro Dati Principali
    pdf.set_font("helvetica", "B", 10)
    pdf.set_fill_color(241, 245, 249)
    pdf.cell(45, 7, "Stato Servizio:", border=1, fill=True)
    pdf.set_font("helvetica", "", 10)
    pdf.cell(145, 7, pulisci_testo(stato_str), border=1, ln=True)

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(45, 7, "Luogo / Comune:", border=1, fill=True)
    pdf.set_font("helvetica", "", 10)
    pdf.cell(145, 7, pulisci_testo(m_ev.get("luogo")), border=1, ln=True)

    d_ini = m_ev["data_inizio"][:10]
    d_fin = (m_ev.get("data_fine") or m_ev["data_inizio"])[:10]
    o_ini = (m_ev.get("ora_inizio") or "--:--")[:5]
    o_fin = (m_ev.get("ora_fine") or "--:--")[:5]

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(45, 7, "Data e Orario:", border=1, fill=True)
    pdf.set_font("helvetica", "", 10)
    pdf.cell(145, 7, pulisci_testo(f"Dal {d_ini} ({o_ini}) al {d_fin} ({o_fin})"), border=1, ln=True)

    pdf.set_font("helvetica", "B", 10)
    pdf.cell(45, 7, "Attivita Svolta:", border=1, fill=True)
    pdf.set_font("helvetica", "", 10)
    pdf.cell(145, 7, pulisci_testo(m_ev.get("tipo_attivita")), border=1, ln=True)

    capo_nome = mappa_volontari.get(m_ev.get("caposquadra_id"), "Non assegnato")
    pdf.set_font("helvetica", "B", 10)
    pdf.cell(45, 7, "Caposquadra:", border=1, fill=True)
    pdf.set_font("helvetica", "", 10)
    pdf.cell(145, 7, pulisci_testo(capo_nome), border=1, ln=True)

    if cat == "Programmata":
        pos_str = ", ".join(m_ev.get("pos_selezionati") or []) or "Nessuno"
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(45, 7, "POS Impiegati:", border=1, fill=True)
        pdf.set_font("helvetica", "", 10)
        pdf.cell(145, 7, pulisci_testo(pos_str), border=1, ln=True)

        autisti_dict = m_ev.get("autisti_mezzi") or {}
        if autisti_dict:
            aut_str = " | ".join([f"{mezzo}: {aut}" for mezzo, aut in autisti_dict.items()])
            pdf.set_font("helvetica", "B", 10)
            pdf.cell(45, 7, "Mezzi e Autisti:", border=1, fill=True)
            pdf.set_font("helvetica", "", 10)
            pdf.multi_cell(145, 7, pulisci_testo(aut_str), border=1)

    pdf.ln(6)

    # Tabella Volontari Presenti
    pdf.set_font("helvetica", "B", 11)
    pdf.set_text_color(30, 58, 138)
    ids_presenti = m_ev.get("volontari_ids") or []
    pdf.cell(0, 8, f"ELENCO VOLONTARI PRESENTI ({len(ids_presenti)})", ln=True)

    pdf.set_font("helvetica", "B", 9)
    pdf.set_fill_color(30, 58, 138)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(12, 7, "N.", border=1, fill=True, align="C")
    pdf.cell(78, 7, "Cognome e Nome", border=1, fill=True)
    pdf.cell(50, 7, "Codice Fiscale", border=1, fill=True)
    pdf.cell(50, 7, "Qualifica / Ruolo", border=1, fill=True, ln=True)

    pdf.set_font("helvetica", "", 9)
    pdf.set_text_color(15, 23, 42)
    mappa_dettagli = {v["id"]: v for v in lista_volontari_completa}

    if not ids_presenti:
        pdf.cell(190, 7, "Nessun volontario registrato.", border=1, ln=True, align="C")
    else:
        for idx, vid in enumerate(ids_presenti, start=1):
            v_info = mappa_dettagli.get(vid, {})
            nome_c = f"{v_info.get('cognome', '')} {v_info.get('nome', '')}".strip() or mappa_volontari.get(vid, "Volontario")
            cf_v = v_info.get("codice_fiscale") or "-"
            ruolo_v = (v_info.get("ruolo") or "volontario").upper()

            pdf.cell(12, 7, str(idx), border=1, align="C")
            pdf.cell(78, 7, pulisci_testo(nome_c), border=1)
            pdf.cell(50, 7, pulisci_testo(cf_v), border=1)
            pdf.cell(50, 7, pulisci_testo(ruolo_v), border=1, ln=True)

    pdf.ln(6)

    # Note Operative
    pdf.set_font("helvetica", "B", 10)
    pdf.set_text_color(30, 58, 138)
    pdf.cell(0, 7, "NOTE OPERATIVE / RELAZIONE DI SERVIZIO:", ln=True)
    pdf.set_font("helvetica", "", 9.5)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(190, 6, pulisci_testo(m_ev.get("note_report") or "Nessuna nota particolare segnalata."), border=1)

    pdf.ln(14)

    # Spazio Firme
    pdf.set_font("helvetica", "B", 9.5)
    pdf.cell(90, 6, "Firma del Caposquadra Responsabile", align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "Visto del Coordinatore / Sindaco", align="C", ln=True)
    pdf.ln(8)
    pdf.cell(90, 6, "___________________________________", align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "___________________________________", align="C", ln=True)

    return bytes(pdf.output())


def banner_feste_e_auguri():
    oggi = date.today()
    # Periodo Natalizio (8 Dicembre - 6 Gennaio)
    if (oggi.month == 12 and oggi.day >= 8) or (oggi.month == 1 and oggi.day <= 6):
        st.markdown(
            """
            <div style="background: linear-gradient(90deg, #991b1b, #b91c1c); color: white; padding: 12px 18px; border-radius: 10px; margin-bottom: 16px; border: 2px solid #facc15; text-align: center;">
                <span style="font-size: 1.15rem; font-weight: bold;">🎄 Buone Feste e Buon Anno a tutti i Volontari della Protezione Civile! ✨</span><br>
                <span style="font-size: 0.9rem; color: #fef08a;">Grazie per il vostro impegno e la vostra disponibilità anche durante le festività.</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        # Mostra l'effetto neve una sola volta per sessione
        if "neve_mostrata" not in st.session_state:
            st.snow()
            st.session_state.neve_mostrata = True
        # Capodanno / Epifania o altre ricorrenze
        elif oggi.month == 4 and oggi.day == 25:
            st.info("🇮🇹 **Buon 25 Aprile** a tutto il gruppo!")
        elif oggi.month == 6 and oggi.day == 2:
            st.info("🇮🇹 **Buona Festa della Repubblica** a tutti i volontari!")

# --- SCHERMATA DI LOGIN ---
if st.session_state.user is None:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.title("🛡️ Protezione Civile")
        st.subheader("Accesso Gestionale Volontari")
        with st.form("login_form"):
            nome_utente = st.text_input("Nome Utente")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Accedi", use_container_width=True, type="primary")
            if submit:
                try:
                    login_email = nome_utente.strip().lower()
                    if "@" not in login_email:
                        login_email = f"{login_email}@pc.local"

                    # Crea una nuova istanza pulita per il login
                    client_login = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
                    res = client_login.auth.sign_in_with_password({"email": login_email, "password": password})

                    if res.user and res.session:
                        client_login.postgrest.auth(res.session.access_token)
                        st.session_state.supabase_client = client_login
                        st.session_state.user = res.user

                        # Legge immediatamente i dati del profilo con il nuovo token attivo
                        prof_res = client_login.table("volontari").select("*").eq("id", res.user.id).execute()
                        if prof_res.data:
                            st.session_state.profilo = prof_res.data[0]
                        else:
                            st.session_state.profilo = {"nome": nome_utente, "cognome": "", "ruolo": "volontario"}
                        st.rerun()
                except Exception:
                    st.error("Nome utente o password non validi.")
    st.stop()

# --- AREA RISERVATA ---
profilo = st.session_state.profilo
ruolo = profilo.get("ruolo", "volontario")

# Gerarchia dei 6 livelli
is_superadmin = (ruolo == "superadmin")
is_admin = ruolo in ["superadmin", "admin"]
puo_anagrafica = ruolo in ["superadmin", "admin", "segreteria"]
puo_mezzi_edit = ruolo in ["superadmin", "admin", "coordinatore"]
puo_missioni_prog = ruolo in ["superadmin", "admin", "coordinatore"]
puo_calendario_edit = ruolo in ["superadmin", "admin", "segreteria", "coordinatore"]
puo_report = ruolo in ["superadmin", "admin", "segreteria", "coordinatore"]
is_caposquadra = ruolo in ["superadmin", "admin", "coordinatore", "caposquadra"]

# Gestione Gruppo Operativo (il Superadmin può cambiare gruppo dal menu laterale)
gruppo_utente = profilo.get("gruppo") or "Vizzolo"
if is_superadmin:
    tutti_vol_gruppi = supabase.table("volontari").select("gruppo").execute().data
    gruppi_esistenti = sorted(list(set([g["gruppo"] for g in tutti_vol_gruppi if g.get("gruppo")] + ["Vizzolo", "Mulazzano", "Cerro"])))
    mio_gruppo = st.sidebar.selectbox(
        "🌐 Gruppo Operativo Attivo:",
        gruppi_esistenti,
        index=gruppi_esistenti.index(gruppo_utente) if gruppo_utente in gruppi_esistenti else 0
    )
else:
    mio_gruppo = gruppo_utente

# Stile grafico personalizzato con titolo dinamico del gruppo nella barra blu
st.markdown(
    f"""
    <style>
    header[data-testid="stHeader"] {{
        background-color: #1e3a8a;
        border-bottom: 3px solid #facc15;
    }}
    header[data-testid="stHeader"]::before {{
        content: "🛡️ PROTEZIONE CIVILE — {mio_gruppo.upper()}";
        position: absolute;
        left: 50%;
        top: 50%;
        transform: translate(-50%, -50%);
        color: #facc15;
        font-weight: bold;
        font-size: 1.02rem;
        white-space: nowrap;
        pointer-events: none;
    }}
    @media (max-width: 600px) {{
        header[data-testid="stHeader"]::before {{
            content: "🛡️ PC {mio_gruppo.upper()}";
            font-size: 0.85rem;
        }}
    }}
    div.stButton > button[kind="primary"] {{
        background-color: #1d4ed8;
        border: none;
    }}
    section[data-testid="stSidebar"] {{
        background-color: #0f172a;
        color: white;
    }}
    section[data-testid="stSidebar"] * {{
        color: #f8fafc !important;
    }}
    section[data-testid="stSidebar"] [data-baseweb="select"] *,
    section[data-testid="stSidebar"] input {{
        color: #1e3a8a !important;
        font-weight: bold !important;
    }}
    [data-testid="stExpandSidebarButton"] svg,
    [data-testid="collapsedControl"] svg {{
        display: none !important;
    }}
    [data-testid="stExpandSidebarButton"]::after,
    [data-testid="collapsedControl"]::after {{
        content: "📖 MENU";
        color: #facc15 !important;
        font-weight: bold;
        font-size: 0.9rem;
        background-color: rgba(255, 255, 255, 0.12);
        padding: 4px 10px;
        border-radius: 6px;
        border: 1px solid #facc15;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

banner_feste_e_auguri()

# Menu Laterale
with st.sidebar:
    nome_completo_sidebar = f"{profilo.get('nome', '')} {profilo.get('cognome', '')}".strip()
    st.markdown(
        f"""
        <div style="background:#1e293b; padding:10px; border-radius:8px; border-left: 4px solid #facc15; margin-bottom:15px;">
            <div style="font-weight:bold; font-size:0.95rem;">{nome_completo_sidebar}</div>
            <div style="font-size:0.8rem; color:#94a3b8 !important;">Livello: <strong style="color:#facc15 !important;">{ruolo.upper()}</strong></div>
            <div style="font-size:0.8rem; color:#94a3b8 !important;">Gruppo: <strong style="color:#38bdf8 !important;">{mio_gruppo}</strong></div>
        </div>
        """,
        unsafe_allow_html=True
    )

    voci_menu = ["Anagrafica Volontari", "Mezzi e Attrezzature", "Anagrafica Locali", "Missioni", "Calendario Eventi"]
    if puo_report:
        voci_menu.append("Grafici e Report")

    scelta = st.radio("Navigazione", voci_menu, key="menu_nav_radio")

    if "ultima_scelta" not in st.session_state:
        st.session_state.ultima_scelta = scelta
    elif st.session_state.ultima_scelta != scelta:
        st.session_state.ultima_scelta = scelta
        st.components.v1.html(
            """
            <script>
            const closeBtn = window.parent.document.querySelector('button[kind="header"], [data-testid="stSidebarCollapseButton"] button');
            if (closeBtn) { closeBtn.click(); }
            </script>
            """,
            height=0
        )

    st.divider()

    with st.expander("🔑 Cambia Password"):
        with st.form("form_cambio_pwd", clear_on_submit=True):
            nuova_pwd = st.text_input("Nuova Password (min. 6 car.)", type="password")
            conf_pwd = st.text_input("Conferma Password", type="password")
            if st.form_submit_button("Aggiorna", use_container_width=True, type="primary"):
                if len(nuova_pwd) < 6:
                    st.warning("Minimo 6 caratteri.")
                elif nuova_pwd != conf_pwd:
                    st.error("Le password non coincidono.")
                else:
                    try:
                        supabase.auth.update_user({"password": nuova_pwd})
                        st.success("Password aggiornata!")
                    except Exception as e:
                        st.error(f"Errore: {e}")

    if st.button("Esci (Logout)", use_container_width=True, type="primary"):
        supabase.auth.sign_out()
        st.session_state.user = None
        st.session_state.profilo = None
        if "supabase_client" in st.session_state:
            del st.session_state.supabase_client
        st.rerun()

mostra_mascotte_assistente(scelta, ruolo)

# ==========================================
# 1. ANAGRAFICA VOLONTARI
# ==========================================
if scelta == "Anagrafica Volontari":
    st.header(f"👥 Anagrafica Volontari — {mio_gruppo}")

    def carica_documento_storage(file_obj, vol_id, prefisso):
        if file_obj is None:
            return None
        estensione = file_obj.name.split(".")[-1].lower()
        percorso = f"{vol_id}/{prefisso}_{int(datetime.now().timestamp())}.{estensione}"
        supabase.storage.from_("documenti-volontari").upload(
            path=percorso,
            file=file_obj.getvalue(),
            file_options={"content-type": file_obj.type, "upsert": "true"}
        )
        return percorso

    ruoli_assegnabili = (
        ["superadmin", "admin", "segreteria", "coordinatore", "caposquadra", "volontario"]
        if is_superadmin else
        ["admin", "segreteria", "coordinatore", "caposquadra", "volontario"]
    )

    if puo_anagrafica:
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            with st.expander("➕ Registra Nuovo Volontario", expanded=False):
                with st.form("nuovo_volontario", clear_on_submit=True):
                    st.markdown(f"**Credenziali e Ruolo (Gruppo: {mio_gruppo})**")
                    c1, c2, c3 = st.columns(3)
                    username_nuovo = c1.text_input("Nome Utente * (es. mario.rossi)")
                    pwd_temp = c2.text_input("Password * (min. 6 car.)", type="password")
                    ruolo_nuovo = c3.selectbox("Livello Accesso", ruoli_assegnabili, index=len(ruoli_assegnabili)-1)

                    st.markdown("**Dati Anagrafici**")
                    c4, c5, c6 = st.columns(3)
                    nome = c4.text_input("Nome *")
                    cognome = c5.text_input("Cognome *")
                    cf = c6.text_input("Codice Fiscale").upper()

                    c7, c8, c9 = st.columns(3)
                    d_nascita = c7.date_input("Data di Nascita", value=None, min_value=date(1940, 1, 1), max_value=date.today())
                    l_nascita = c8.text_input("Luogo di Nascita")
                    tel = c9.text_input("Telefono")

                    indirizzo = st.text_input("Indirizzo di Residenza")

                    st.markdown("**Patente e Documenti (Foto)**")
                    cp1, cp2 = st.columns(2)
                    cat_patente = cp1.text_input("Categoria Patente (es. B, C, DE)")
                    scad_patente = cp2.date_input("Scadenza Patente", value=None)

                    cf1, cf2 = st.columns(2)
                    file_patente = cf1.file_uploader("Foto Patente (JPG/PNG)", type=["jpg", "jpeg", "png"])
                    file_ci = cf2.file_uploader("Foto Carta d'Identità (JPG/PNG)", type=["jpg", "jpeg", "png"])

                    st.markdown("**Dati Sanitari e Operativi**")
                    c10, c11 = st.columns([1, 2])
                    sangue = c10.text_input("Gruppo Sanguigno")
                    allergie = c11.text_input("Allergie / Intolleranze")

                    c12, c13 = st.columns(2)
                    stato_op = c12.selectbox("Stato Attuale", ["Attivo", "Sospeso", "Inattivo"])
                    d_ult_att = c13.date_input("Data Ultima Attività / Iscrizione", value=date.today())

                    if st.form_submit_button("Crea Account e Scheda Volontario", type="primary"):
                        if not (nome and cognome and username_nuovo and pwd_temp):
                            st.warning("Nome, Cognome, Nome Utente e Password sono obbligatori.")
                        elif len(pwd_temp) < 6:
                            st.warning("La password deve avere almeno 6 caratteri.")
                        else:
                            try:
                                user_clean = username_nuovo.strip().lower()
                                email_fittizia = user_clean if "@" in user_clean else f"{user_clean}@pc.local"

                                temp_client = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
                                res_auth = temp_client.auth.sign_up({"email": email_fittizia, "password": pwd_temp})

                                if res_auth.user:
                                    nuovo_vol_id = res_auth.user.id
                                    path_pat = carica_documento_storage(file_patente, nuovo_vol_id, "patente")
                                    path_ci = carica_documento_storage(file_ci, nuovo_vol_id, "ci")

                                    temp_client.table("volontari").upsert({
                                        "id": nuovo_vol_id,
                                        "gruppo": mio_gruppo,
                                        "username": user_clean,
                                        "email": email_fittizia,
                                        "nome": nome.strip(),
                                        "cognome": cognome.strip(),
                                        "codice_fiscale": cf.strip() if cf.strip() else None,
                                        "data_nascita": str(d_nascita) if d_nascita else None,
                                        "luogo_nascita": l_nascita.strip(),
                                        "indirizzo_residenza": indirizzo.strip(),
                                        "telefono": tel.strip(),
                                        "ruolo": ruolo_nuovo,
                                        "gruppo_sanguigno": sangue.strip(),
                                        "allergie_intolleranze": allergie.strip(),
                                        "stato_operativo": stato_op,
                                        "data_ultima_attivita": str(d_ult_att) if d_ult_att else str(date.today()),
                                        "categoria_patente": cat_patente.strip().upper(),
                                        "scadenza_patente": str(scad_patente) if scad_patente else None,
                                        "foto_patente_path": path_pat,
                                        "foto_ci_path": path_ci
                                    }).execute()

                                    st.success(f"Account creato per {nome} {cognome} nel gruppo {mio_gruppo}!")
                                    st.rerun()
                                else:
                                    st.error("Impossibile creare l'utente. Verifica che il Nome Utente non sia già in uso.")
                            except Exception as e:
                                st.error(f"Errore creazione utente: {e}")

    # Carica solo i volontari del gruppo attivo
    volontari_data = supabase.table("volontari").select("*").eq("gruppo", mio_gruppo).order("cognome").execute().data
    attestati_data = supabase.table("attestati").select("*").order("data_scadenza").execute().data

    if volontari_data:
        if puo_anagrafica:
            with col_btn2:
                with st.expander("✏️ Modifica o Gestisci Volontario", expanded=False):
                    opz_mod = {f"{v['cognome']} {v['nome']} ({v['ruolo'].upper()})": v for v in volontari_data}
                    sel_mod_nome = st.selectbox("Scegli volontario:", list(opz_mod.keys()))
                    v_mod = opz_mod[sel_mod_nome]

                    with st.form("form_modifica_vol"):
                        mc1, mc2, mc3 = st.columns(3)
                        m_nome = mc1.text_input("Nome", value=v_mod.get("nome") or "")
                        m_cognome = mc2.text_input("Cognome", value=v_mod.get("cognome") or "")
                        m_cf = mc3.text_input("Codice Fiscale", value=v_mod.get("codice_fiscale") or "").upper()

                        mc4, mc5, mc6 = st.columns(3)
                        val_dn = datetime.strptime(v_mod["data_nascita"], "%Y-%m-%d").date() if v_mod.get("data_nascita") else None
                        m_dnascita = mc4.date_input("Data di Nascita", value=val_dn, min_value=date(1940, 1, 1), max_value=date.today())
                        m_lnascita = mc5.text_input("Luogo di Nascita", value=v_mod.get("luogo_nascita") or "")
                        m_tel = mc6.text_input("Telefono", value=v_mod.get("telefono") or "")

                        m_indirizzo = st.text_input("Indirizzo di Residenza", value=v_mod.get("indirizzo_residenza") or "")

                        mcp1, mcp2 = st.columns(2)
                        m_cat_pat = mcp1.text_input("Categoria Patente", value=v_mod.get("categoria_patente") or "")
                        val_sp = datetime.strptime(v_mod["scadenza_patente"], "%Y-%m-%d").date() if v_mod.get("scadenza_patente") else None
                        m_scad_pat = mcp2.date_input("Scadenza Patente", value=val_sp)

                        mcf1, mcf2 = st.columns(2)
                        m_file_pat = mcf1.file_uploader("Aggiorna Foto Patente", type=["jpg", "jpeg", "png"], key="mod_pat")
                        m_file_ci = mcf2.file_uploader("Aggiorna Foto CI", type=["jpg", "jpeg", "png"], key="mod_ci")

                        mc7, mc8, mc9 = st.columns([1, 1, 2])
                        idx_ruolo = ruoli_assegnabili.index(v_mod.get("ruolo")) if v_mod.get("ruolo") in ruoli_assegnabili else len(ruoli_assegnabili)-1
                        m_ruolo = mc7.selectbox("Livello Accesso", ruoli_assegnabili, index=idx_ruolo)
                        m_sangue = mc8.text_input("Gruppo Sanguigno", value=v_mod.get("gruppo_sanguigno") or "")
                        m_allergie = mc9.text_input("Allergie / Intolleranze", value=v_mod.get("allergie_intolleranze") or "")

                        mc10, mc11 = st.columns(2)
                        stati_lista = ["Attivo", "Sospeso", "Inattivo"]
                        idx_stato = stati_lista.index(v_mod.get("stato_operativo")) if v_mod.get("stato_operativo") in stati_lista else 0
                        m_stato = mc10.selectbox("Stato Attuale", stati_lista, index=idx_stato)
                        val_ua = datetime.strptime(v_mod["data_ultima_attivita"], "%Y-%m-%d").date() if v_mod.get("data_ultima_attivita") else date.today()
                        m_ult_att = mc11.date_input("Data Ultima Attività", value=val_ua)
                        if is_superadmin:
                            mg1, mg2 = st.columns(2)
                            g_attuale = v_mod.get("gruppo") or mio_gruppo
                            idx_g = gruppi_esistenti.index(g_attuale) if g_attuale in gruppi_esistenti else 0
                            m_gruppo_sel = mg1.selectbox("Gruppo Appartenenza", gruppi_esistenti, index=idx_g)
                            m_gruppo_nuovo = mg2.text_input("Oppure nuovo nome Gruppo:", value="").strip()
                            m_gruppo_finale = m_gruppo_nuovo if m_gruppo_nuovo else m_gruppo_sel
                        else:
                            m_gruppo_finale = v_mod.get("gruppo") or mio_gruppo

                        if st.form_submit_button("Salva Modifiche", type="primary"):
                            aggiornamenti = {
                                "nome": m_nome.strip(),
                                "cognome": m_cognome.strip(),
                                "codice_fiscale": m_cf.strip() if m_cf.strip() else None,
                                "data_nascita": str(m_dnascita) if m_dnascita else None,
                                "luogo_nascita": m_lnascita.strip(),
                                "indirizzo_residenza": m_indirizzo.strip(),
                                "telefono": m_tel.strip(),
                                "categoria_patente": m_cat_pat.strip().upper(),
                                "scadenza_patente": str(m_scad_pat) if m_scad_pat else None,
                                "ruolo": m_ruolo,
                                "gruppo": m_gruppo_finale,
                                "gruppo_sanguigno": m_sangue.strip(),
                                "allergie_intolleranze": m_allergie.strip(),
                                "stato_operativo": m_stato,
                                "data_ultima_attivita": str(m_ult_att) if m_ult_att else None
                            }

                            if m_file_pat:
                                aggiornamenti["foto_patente_path"] = carica_documento_storage(m_file_pat, v_mod["id"], "patente")
                            if m_file_ci:
                                aggiornamenti["foto_ci_path"] = carica_documento_storage(m_file_ci, v_mod["id"], "ci")

                            supabase.table("volontari").update(aggiornamenti).eq("id", v_mod["id"]).execute()
                            st.success("Scheda aggiornata!")
                            st.rerun()

                    if is_admin:
                        st.divider()
                        st.markdown("🔑 **Reimposta Password Dimenticata**")
                        with st.form("form_reset_pwd_admin", clear_on_submit=True):
                            rp1, rp2 = st.columns([2, 1])
                            nuova_pwd_vol = rp1.text_input(f"Nuova password per {v_mod['nome']}", type="password")
                            if rp2.form_submit_button("Aggiorna Password", use_container_width=True):
                                if len(nuova_pwd_vol) < 6:
                                    st.warning("Minimo 6 caratteri.")
                                else:
                                    try:
                                        supabase.rpc("admin_reimposta_password", {
                                            "p_volontario_id": v_mod["id"],
                                            "p_nuova_password": nuova_pwd_vol
                                        }).execute()
                                        st.success("Password aggiornata!")
                                    except Exception as e:
                                        st.error(f"Errore: {e}")

                    if is_admin and v_mod["id"] != st.session_state.user.id:
                        st.divider()
                        conferma_del = st.checkbox(f"Confermo eliminazione definitiva di {v_mod['nome']} {v_mod['cognome']}", key="chk_del_vol")
                        if st.button("🗑️ Elimina Volontario Definitivamente", disabled=not conferma_del):
                            try:
                                supabase.rpc("elimina_volontario_completo", {"p_volontario_id": v_mod["id"]}).execute()
                                st.success("Volontario eliminato.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Errore: {e}")
        # --- IMPORTAZIONE MASSIVA DA CSV (Excel) ---
    if puo_anagrafica:
        with st.expander("📤 Importa Volontari da File CSV (Excel)", expanded=False):
            # Il Superadmin può scegliere qualsiasi gruppo o scriverne uno nuovo
            if is_superadmin:
                col_g1, col_g2 = st.columns(2)
                gruppo_scelto_csv = col_g1.selectbox(
                    "Gruppo esistente:",
                    gruppi_esistenti,
                    index=gruppi_esistenti.index(mio_gruppo) if mio_gruppo in gruppi_esistenti else 0,
                    key="sel_gruppo_csv"
                )
                nuovo_gruppo_txt = col_g2.text_input("Oppure scrivi nome nuovo Gruppo/Comune:", key="new_gruppo_csv").strip()
                gruppo_dest_csv = nuovo_gruppo_txt if nuovo_gruppo_txt else gruppo_scelto_csv
            else:
                gruppo_dest_csv = mio_gruppo

            st.info(f"I volontari del file verranno importati nel gruppo: **{gruppo_dest_csv}**")

            modello_csv = (
                "nome;cognome;username;password;ruolo;codice_fiscale;data_nascita;luogo_nascita;indirizzo_residenza;telefono;categoria_patente;scadenza_patente;gruppo_sanguigno;allergie_intolleranze\n"
                "Mario;Rossi;mario.rossi;Volontario2026!;volontario;RSSMRA80A01F205X;1980-01-01;Milano;Via Roma 10;3331234567;B;2030-05-15;0+;Nessuna\n"
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 Scarica Modello CSV di Esempio",
                data=modello_csv,
                file_name="modello_importazione_volontari.csv",
                mime="text/csv"
            )

            file_csv = st.file_uploader("Carica il file CSV compilato", type=["csv"], key="upload_csv_vol")
            if file_csv is not None:
                try:
                    try:
                        df_import = pd.read_csv(file_csv, sep=None, engine="python", dtype=str, encoding="utf-8-sig").fillna("")
                    except UnicodeDecodeError:
                        file_csv.seek(0)
                        df_import = pd.read_csv(file_csv, sep=None, engine="python", dtype=str, encoding="latin-1").fillna("")
                    st.write("Anteprima righe rilevate:", df_import[["nome", "cognome", "username", "ruolo"]].head())

                    if st.button("🚀 Avvia Importazione Massiva", type="primary"):
                        creati = 0
                        errori = []
                        barra = st.progress(0)
                        tot_righe = len(df_import)

                        for idx, row in df_import.iterrows():
                            nome_i = row.get("nome", "").strip()
                            cognome_i = row.get("cognome", "").strip()
                            user_i = row.get("username", "").strip().lower()
                            pwd_i = row.get("password", "").strip()
                            ruolo_i = row.get("ruolo", "volontario").strip().lower()

                            if ruolo_i not in ruoli_assegnabili:
                                ruolo_i = "volontario"

                            if not (nome_i and cognome_i and user_i and len(pwd_i) >= 6):
                                errori.append(f"Riga {idx+2}: dati obbligatori mancanti o password < 6 caratteri ({user_i})")
                                continue

                            try:
                                email_fit = user_i if "@" in user_i else f"{user_i}@pc.local"
                                temp_c = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
                                res_a = temp_c.auth.sign_up({"email": email_fit, "password": pwd_i})

                                if res_a.user:
                                    cf_i = row.get("codice_fiscale", "").strip().upper() or None
                                    dn_i = row.get("data_nascita", "").strip() or None
                                    sp_i = row.get("scadenza_patente", "").strip() or None

                                    supabase.table("volontari").upsert({
                                        "id": res_a.user.id,
                                        "gruppo": gruppo_dest_csv,
                                        "username": user_i,
                                        "email": email_fit,
                                        "nome": nome_i,
                                        "cognome": cognome_i,
                                        "ruolo": ruolo_i,
                                        "codice_fiscale": cf_i,
                                        "data_nascita": dn_i,
                                        "luogo_nascita": row.get("luogo_nascita", "").strip(),
                                        "indirizzo_residenza": row.get("indirizzo_residenza", "").strip(),
                                        "telefono": row.get("telefono", "").strip(),
                                        "categoria_patente": row.get("categoria_patente", "").strip().upper(),
                                        "scadenza_patente": sp_i,
                                        "gruppo_sanguigno": row.get("gruppo_sanguigno", "").strip(),
                                        "allergie_intolleranze": row.get("allergie_intolleranze", "").strip(),
                                        "stato_operativo": "Attivo",
                                        "data_ultima_attivita": str(date.today())
                                    }).execute()
                                    creati += 1
                                else:
                                    errori.append(f"Riga {idx+2}: utente '{user_i}' già esistente.")
                            except Exception as ex_row:
                                errori.append(f"Riga {idx+2} ({user_i}): {ex_row}")

                            barra.progress((idx + 1) / tot_righe)

                        st.success(f"Importazione completata: {creati} volontari creati in {gruppo_dest_csv}!")
                        if errori:
                            st.warning("Alcune righe non sono state importate:")
                            for err in errori:
                                st.write(f"- {err}")
                        if creati > 0:
                            st.rerun()
                except Exception as e_csv:
                    st.error(f"Errore lettura file CSV: {e_csv}")

        righe = []
        for v in volontari_data:
            puo_vedere_sensibili = is_caposquadra or puo_anagrafica or (v["id"] == st.session_state.user.id)
            ult_att_str = v.get("data_ultima_attivita")
            if ult_att_str:
                gg_inatt = (date.today() - datetime.strptime(ult_att_str, "%Y-%m-%d").date()).days
                inattivita_txt = "0 gg (Oggi)" if gg_inatt <= 0 else (f"⚠️ {gg_inatt} gg" if gg_inatt > 60 else f"{gg_inatt} gg")
            else:
                inattivita_txt = "Non rilevata"

            stato_attuale = v.get("stato_operativo") or "Attivo"
            stato_badge = f"🟢 {stato_attuale}" if stato_attuale == "Attivo" else f"🔴 {stato_attuale}"

            pat_cat = v.get("categoria_patente") or "-"
            pat_scad = calcola_stato_scadenza(v.get("scadenza_patente")) if v.get("scadenza_patente") else ""
            patente_txt = f"{pat_cat} ({pat_scad})" if pat_scad else pat_cat

            note_sanitarie = indirizzo_vis = cf_vis = nascita_vis = "🔒 Riservato"
            if puo_vedere_sensibili:
                all_txt = v.get("allergie_intolleranze") or "Nessuna"
                gr_txt = f" (Gr. {v['gruppo_sanguigno']})" if v.get("gruppo_sanguigno") else ""
                note_sanitarie = f"{all_txt}{gr_txt}"
                indirizzo_vis = v.get("indirizzo_residenza") or "-"
                cf_vis = v.get("codice_fiscale") or "-"
                dn = v.get("data_nascita") or ""
                ln = v.get("luogo_nascita") or ""
                nascita_vis = f"{ln} ({dn})" if (ln or dn) else "-"

            righe.append({
                "Cognome": v["cognome"],
                "Nome": v["nome"],
                "Stato": stato_badge,
                "Inattività": inattivita_txt,
                "Ruolo": v["ruolo"].upper(),
                "Patente": patente_txt,
                "Codice Fiscale": cf_vis,
                "Nascita": nascita_vis,
                "Residenza": indirizzo_vis,
                "Telefono": v.get("telefono") or "-",
                "Allergie / Sanitari": note_sanitarie
            })
        st.dataframe(pd.DataFrame(righe), use_container_width=True, hide_index=True)
        
        st.divider()
        if volontari_data:
            opzioni_vol = {f"{v['cognome']} {v['nome']}": v for v in volontari_data}
            vol_scelto_nome = st.selectbox(
                "Seleziona un volontario per Documenti e Corsi:",
                list(opzioni_vol.keys()),
                key=f"sel_doc_{mio_gruppo}"
            )
            vol_scelto = opzioni_vol.get(vol_scelto_nome, volontari_data[0])
            vol_scelto_id = vol_scelto["id"]

            if is_caposquadra or puo_anagrafica or (vol_scelto_id == st.session_state.user.id):
                st.subheader(f"🪪 Documenti Allegati di {vol_scelto_nome}")
                cdoc1, cdoc2 = st.columns(2)
                with cdoc1:
                    if vol_scelto.get("foto_patente_path"):
                        signed_pat = supabase.storage.from_("documenti-volontari").create_signed_url(vol_scelto["foto_patente_path"], 60)
                        st.image(signed_pat["signedURL"], caption=f"Patente ({vol_scelto.get('categoria_patente') or 'N/D'})", use_container_width=True)
                    else:
                        st.info("Nessuna foto patente caricata.")
                with cdoc2:
                    if vol_scelto.get("foto_ci_path"):
                        signed_ci = supabase.storage.from_("documenti-volontari").create_signed_url(vol_scelto["foto_ci_path"], 60)
                        st.image(signed_ci["signedURL"], caption="Carta d'Identità", use_container_width=True)
                    else:
                        st.info("Nessuna foto Carta d'Identità caricata.")

            st.subheader(f"🎓 Corsi e Attestati di {vol_scelto_nome}")
            if puo_anagrafica:
                with st.form("nuovo_corso", clear_on_submit=True):
                    cc1, cc2, cc3, cc4 = st.columns([2, 1, 1, 1])
                    corso = cc1.text_input("Nome Corso (es. Antincendio, Patente C)")
                    d_cons = cc2.date_input("Data Conseguimento", value=None)
                    d_scad = cc3.date_input("Data Scadenza", value=None)
                    if cc4.form_submit_button("Aggiungi Corso", use_container_width=True):
                        if corso:
                            supabase.table("attestati").insert({
                                "volontario_id": vol_scelto_id,
                                "nome_corso": corso,
                                "data_conseguimento": str(d_cons) if d_cons else None,
                                "data_scadenza": str(d_scad) if d_scad else None
                            }).execute()
                            st.success("Attestato aggiunto!")
                            st.rerun()

            att_vol = [a for a in attestati_data if a["volontario_id"] == vol_scelto_id]
            if not att_vol:
                st.info("Nessun attestato registrato per questo volontario.")
            else:
                for a in att_vol:
                    col_a, col_b = st.columns([4, 1])
                    col_a.write(f"**{a['nome_corso']}** — {calcola_stato_scadenza(a.get('data_scadenza'))}")
                    if puo_anagrafica:
                        if col_b.button("Elimina", key=f"del_att_{a['id']}"):
                            supabase.table("attestati").delete().eq("id", a["id"]).execute()
                            st.rerun()
        else:
            st.info(f"Nessun volontario registrato nel gruppo {mio_gruppo}. Usa i moduli qui sopra o importa un CSV.")

# ==========================================
# 2. MEZZI E ATTREZZATURE
# ==========================================
elif scelta == "Mezzi e Attrezzature":
    st.header(f"🚒 Mezzi e Attrezzature — {mio_gruppo}")

    def carica_foto_mezzo(file_obj):
        if file_obj is None:
            return None
        estensione = file_obj.name.split(".")[-1].lower()
        percorso = f"mezzo_{int(datetime.now().timestamp())}.{estensione}"
        supabase.storage.from_("foto-mezzi").upload(
            path=percorso,
            file=file_obj.getvalue(),
            file_options={"content-type": file_obj.type, "upsert": "true"}
        )
        return supabase.storage.from_("foto-mezzi").get_public_url(percorso)

    def etichetta_mezzo(m):
        ident = m.get("targa") or m.get("matricola") or m.get("targa_matricola") or "N/D"
        desc = f"{m.get('marca') or ''} {m.get('modello') or ''}".strip() or m.get("marca_modello") or m.get("nome") or ""
        return f"{ident} - {desc}"

    # Carica solo i mezzi del gruppo attivo
    mezzi = supabase.table("mezzi_attrezzature").select("*").eq("gruppo", mio_gruppo).order("pos_gruppo").execute().data
    anomalie = supabase.table("anomalie_mezzi").select("*").order("data_segnalazione", desc=True).execute().data

    # --- BANNER ALERT SCADENZE ---
    avvisi_scadenze = []
    for m in mezzi:
        etichetta = etichetta_mezzo(m)
        controlli = [
            ("Revisione", m.get("scadenza_revisione")),
            ("Assicurazione", m.get("scadenza_assicurazione")),
            ("Bollo", m.get("scadenza_bollo")),
            ("Manutenzione", m.get("prossima_manutenzione"))
        ]
        for nome_scad, data_scad in controlli:
            if data_scad:
                gg = (datetime.strptime(data_scad, "%Y-%m-%d").date() - date.today()).days
                if gg < 0:
                    avvisi_scadenze.append(f"🔴 **SCADUTA** {nome_scad} su **{etichetta}** (il {data_scad})")
                elif gg <= 30:
                    avvisi_scadenze.append(f"🟠 **In scadenza tra {gg} gg** {nome_scad} su **{etichetta}** ({data_scad})")

    if avvisi_scadenze:
        with st.expander(f"🚨 ATTENZIONE: {len(avvisi_scadenze)} Scadenze da verificare!", expanded=True):
            for avv in avvisi_scadenze:
                st.markdown(avv)

    # --- PANNELLI CREAZIONE E MODIFICA (Superadmin, Admin, Coordinatore) ---
    if puo_mezzi_edit:
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            with st.expander("➕ Aggiungi Nuovo Mezzo / Attrezzatura", expanded=False):
                tipo_scelto = st.radio("Seleziona Tipologia *", ["Mezzo", "Attrezzatura"], horizontal=True, key="tipo_nuovo_m")
                
                with st.form("nuovo_mezzo", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    targa = c1.text_input("Targa (es. ZA181MK)").upper()
                    matricola = c2.text_input("Matricola (es. MAT-01)").upper()
                    
                    c3, c4 = st.columns(2)
                    marca = c3.text_input("Marca * (es. Mitsubishi / Honda)")
                    modello = c4.text_input("Modello * (es. Pajero Pinin / EU22i)")

                    c5, c6 = st.columns(2)
                    pos_gruppo = c5.text_input("POS / Gruppo Emergenza (es. POS AIB)")
                    stato_m = c6.selectbox("Stato Operativo", ["Operativo", "In manutenzione", "Fuori servizio"])

                    foto_file = st.file_uploader("Foto Mezzo / Attrezzatura (JPG/PNG)", type=["jpg", "jpeg", "png"])

                    km = 0
                    scad_rev = scad_ass = scad_bollo = ult_manut = prox_manut = None

                    if tipo_scelto == "Mezzo":
                        km = st.number_input("Chilometri Attuali", min_value=0, step=10)
                        s1, s2, s3 = st.columns(3)
                        scad_rev = s1.date_input("Scad. Revisione", value=None)
                        scad_ass = s2.date_input("Scad. Assicurazione", value=None)
                        scad_bollo = s3.date_input("Scad. Bollo", value=None)
                    else:
                        m1_col, m2_col = st.columns(2)
                        ult_manut = m1_col.date_input("Ultima Manutenzione", value=date.today())
                        prox_manut = m2_col.date_input("Prossima Manutenzione", value=None)

                    if st.form_submit_button("Salva in Anagrafica", type="primary"):
                        if marca or modello:
                            url_foto = carica_foto_mezzo(foto_file)
                            nome_completo = f"{marca.strip()} {modello.strip()}".strip()
                            ident_principale = targa.strip() if targa.strip() else matricola.strip()
                            supabase.table("mezzi_attrezzature").insert({
                                "gruppo": mio_gruppo,
                                "nome": nome_completo,
                                "marca": marca.strip(),
                                "modello": modello.strip(),
                                "marca_modello": nome_completo,
                                "targa": targa.strip(),
                                "matricola": matricola.strip(),
                                "targa_matricola": ident_principale,
                                "tipo": tipo_scelto,
                                "pos_gruppo": pos_gruppo.strip().upper(),
                                "foto_path": url_foto,
                                "km_attuali": km if tipo_scelto == "Mezzo" else 0,
                                "scadenza_revisione": str(scad_rev) if scad_rev else None,
                                "scadenza_assicurazione": str(scad_ass) if scad_ass else None,
                                "scadenza_bollo": str(scad_bollo) if scad_bollo else None,
                                "ultima_manutenzione": str(ult_manut) if ult_manut else None,
                                "prossima_manutenzione": str(prox_manut) if prox_manut else None,
                                "stato": stato_m
                            }).execute()
                            st.success(f"{tipo_scelto} salvato nel gruppo {mio_gruppo}!")
                            st.rerun()
                        else:
                            st.warning("Inserisci almeno Marca o Modello.")

        with col_m2:
            with st.expander("✏️ Modifica Dati, Foto o Scadenze Esistenti", expanded=False):
                if not mezzi:
                    st.info("Salva prima almeno un mezzo o attrezzatura per poterlo modificare.")
                else:
                    opz_mod_m = {f"{etichetta_mezzo(m)} (ID:{m['id']})": m for m in mezzi}
                    sel_m_mod = st.selectbox("Scegli veicolo/attrezzatura da modificare:", list(opz_mod_m.keys()))
                    m_edit = opz_mod_m[sel_m_mod]

                    with st.form("form_modifica_mezzo"):
                        mc1, mc2 = st.columns(2)
                        e_targa = mc1.text_input("Targa", value=m_edit.get("targa") or "").upper()
                        e_matr = mc2.text_input("Matricola", value=m_edit.get("matricola") or "").upper()

                        mc3, mc4 = st.columns(2)
                        e_marca = mc3.text_input("Marca", value=m_edit.get("marca") or "")
                        e_modello = mc4.text_input("Modello", value=m_edit.get("modello") or m_edit.get("nome") or "")

                        mc5, mc6 = st.columns(2)
                        e_pos = mc5.text_input("POS / Gruppo Emergenza", value=m_edit.get("pos_gruppo") or "")
                        stati_m_lista = ["Operativo", "In manutenzione", "Fuori servizio"]
                        idx_sm = stati_m_lista.index(m_edit.get("stato")) if m_edit.get("stato") in stati_m_lista else 0
                        e_stato = mc6.selectbox("Stato Operativo", stati_m_lista, index=idx_sm)

                        e_foto = st.file_uploader("Cambia Foto (opzionale)", type=["jpg", "jpeg", "png"], key="mod_foto_m")

                        nome_agg = f"{e_marca.strip()} {e_modello.strip()}".strip()
                        ident_agg = e_targa.strip() if e_targa.strip() else e_matr.strip()

                        agg_mezzo = {
                            "nome": nome_agg,
                            "marca": e_marca.strip(),
                            "modello": e_modello.strip(),
                            "marca_modello": nome_agg,
                            "targa": e_targa.strip(),
                            "matricola": e_matr.strip(),
                            "targa_matricola": ident_agg,
                            "pos_gruppo": e_pos.strip().upper(),
                            "stato": e_stato
                        }
                        if e_foto:
                            agg_mezzo["foto_path"] = carica_foto_mezzo(e_foto)

                        if m_edit["tipo"] == "Mezzo":
                            e_km = st.number_input("Chilometri", min_value=0, value=int(m_edit.get("km_attuali") or 0))
                            es1, es2, es3 = st.columns(3)
                            v_rev = datetime.strptime(m_edit["scadenza_revisione"], "%Y-%m-%d").date() if m_edit.get("scadenza_revisione") else None
                            v_ass = datetime.strptime(m_edit["scadenza_assicurazione"], "%Y-%m-%d").date() if m_edit.get("scadenza_assicurazione") else None
                            v_bol = datetime.strptime(m_edit["scadenza_bollo"], "%Y-%m-%d").date() if m_edit.get("scadenza_bollo") else None
                            
                            e_rev = es1.date_input("Scad. Revisione", value=v_rev)
                            e_ass = es2.date_input("Scad. Assicurazione", value=v_ass)
                            e_bol = es3.date_input("Scad. Bollo", value=v_bol)

                            agg_mezzo.update({
                                "km_attuali": e_km,
                                "scadenza_revisione": str(e_rev) if e_rev else None,
                                "scadenza_assicurazione": str(e_ass) if e_ass else None,
                                "scadenza_bollo": str(e_bol) if e_bol else None
                            })
                        else:
                            em1, em2 = st.columns(2)
                            v_um = datetime.strptime(m_edit["ultima_manutenzione"], "%Y-%m-%d").date() if m_edit.get("ultima_manutenzione") else None
                            v_pm = datetime.strptime(m_edit["prossima_manutenzione"], "%Y-%m-%d").date() if m_edit.get("prossima_manutenzione") else None
                            e_um = em1.date_input("Ultima Manutenzione", value=v_um)
                            e_pm = em2.date_input("Prossima Manutenzione", value=v_pm)

                            agg_mezzo.update({
                                "ultima_manutenzione": str(e_um) if e_um else None,
                                "prossima_manutenzione": str(e_pm) if e_pm else None
                            })

                        if st.form_submit_button("Salva Modifiche", type="primary"):
                            supabase.table("mezzi_attrezzature").update(agg_mezzo).eq("id", m_edit["id"]).execute()
                            st.success("Dati aggiornati!")
                            st.rerun()

                    if is_admin:
                        st.divider()
                        if st.button("🗑️ Elimina questo Mezzo/Attrezzatura", key="del_mezzo_btn"):
                            supabase.table("mezzi_attrezzature").delete().eq("id", m_edit["id"]).execute()
                            st.success("Elemento eliminato.")
                            st.rerun()

    if puo_mezzi_edit:
        with st.expander("📤 Importa Mezzi / Attrezzature da File CSV (Excel)", expanded=False):
            modello_m_csv = (
                "tipo;targa;matricola;marca;modello;pos_gruppo;km_attuali;scadenza_revisione;scadenza_assicurazione;scadenza_bollo;ultima_manutenzione;prossima_manutenzione;stato\n"
                "Mezzo;ZA181MK;;Mitsubishi;Pajero Pinin;POS AIB;85400;2027-05-20;2026-11-30;2027-01-31;;;Operativo\n"
                "Attrezzatura;;MAT-01;Honda;Generatore EU22i;POS IDRO;0;;;;2026-06-01;2027-06-01;Operativo\n"
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 Scarica Modello CSV Mezzi/Attrezzature",
                data=modello_m_csv,
                file_name="modello_importazione_mezzi.csv",
                mime="text/csv"
            )

            file_m_csv = st.file_uploader("Carica il file CSV compilato", type=["csv"], key="upload_csv_mezzi")
            if file_m_csv is not None:
                try:
                    try:
                        df_m = pd.read_csv(file_m_csv, sep=None, engine="python", dtype=str, encoding="utf-8-sig").fillna("")
                    except UnicodeDecodeError:
                        file_m_csv.seek(0)
                        df_m = pd.read_csv(file_m_csv, sep=None, engine="python", dtype=str, encoding="latin-1").fillna("")
                    
                    st.write("Anteprima righe:", df_m[["tipo", "targa", "matricola", "marca", "modello", "pos_gruppo"]].head())

                    if st.button("🚀 Avvia Importazione Mezzi", type="primary"):
                        importati = 0
                        for _, row in df_m.iterrows():
                            tipo_r = row.get("tipo", "Mezzo").strip().capitalize()
                            if tipo_r not in ["Mezzo", "Attrezzatura"]:
                                tipo_r = "Mezzo"
                            targa_r = row.get("targa", "").strip().upper()
                            matr_r = row.get("matricola", "").strip().upper()
                            marca_r = row.get("marca", "").strip()
                            modello_r = row.get("modello", "").strip()
                            if not (marca_r or modello_r):
                                continue

                            nome_comp = f"{marca_r} {modello_r}".strip()
                            ident_princ = targa_r if targa_r else matr_r
                            km_val = int(row.get("km_attuali")) if row.get("km_attuali", "").strip().isdigit() else 0
                            stato_r = row.get("stato", "Operativo").strip()
                            if stato_r not in ["Operativo", "In manutenzione", "Fuori servizio"]:
                                stato_r = "Operativo"

                            supabase.table("mezzi_attrezzature").insert({
                                "gruppo": mio_gruppo,
                                "tipo": tipo_r,
                                "targa": targa_r,
                                "matricola": matr_r,
                                "targa_matricola": ident_princ,
                                "marca": marca_r,
                                "modello": modello_r,
                                "marca_modello": nome_comp,
                                "nome": nome_comp,
                                "pos_gruppo": row.get("pos_gruppo", "").strip().upper(),
                                "km_attuali": km_val,
                                "scadenza_revisione": row.get("scadenza_revisione", "").strip() or None,
                                "scadenza_assicurazione": row.get("scadenza_assicurazione", "").strip() or None,
                                "scadenza_bollo": row.get("scadenza_bollo", "").strip() or None,
                                "ultima_manutenzione": row.get("ultima_manutenzione", "").strip() or None,
                                "prossima_manutenzione": row.get("prossima_manutenzione", "").strip() or None,
                                "stato": stato_r
                            }).execute()
                            importati += 1

                        st.success(f"Importati {importati} elementi nel gruppo {mio_gruppo}!")
                        st.rerun()
                except Exception as e_m:
                    st.error(f"Errore lettura CSV: {e_m}")

    if mezzi:
        lista_pos = sorted(list(set([m.get("pos_gruppo") or "Senza POS" for m in mezzi])))
        filtro_pos = st.multiselect("Filtra per POS / Gruppo Emergenza:", lista_pos, default=lista_pos)

        for m in mezzi:
            pos_attuale = m.get("pos_gruppo") or "Senza POS"
            if pos_attuale not in filtro_pos:
                continue

            with st.container(border=True):
                c_img, c_info, c_stato = st.columns([1.2, 4, 2])

                with c_img:
                    if m.get("foto_path"):
                        st.image(m["foto_path"], use_container_width=True)
                    else:
                        icona = "🚒" if m["tipo"] == "Mezzo" else "⚙️"
                        st.markdown(f"<div style='font-size: 3rem; text-align: center; padding: 10px;'>{icona}</div>", unsafe_allow_html=True)

                with c_info:
                    targa_val = m.get("targa") or "-"
                    matr_val = m.get("matricola") or "-"
                    marca_val = m.get("marca") or "-"
                    modello_val = m.get("modello") or m.get("nome") or "-"

                    titolo_riga = f"Targa: {targa_val}" if targa_val != "-" else f"Matricola: {matr_val}"
                    sottotitolo_id = f"Matricola: {matr_val}" if targa_val != "-" else ""

                    st.markdown(f"### {titolo_riga}")
                    st.markdown(f"**Marca:** {marca_val} | **Modello:** {modello_val} {f'| **Matr.:** {matr_val}' if sottotitolo_id else ''} • `{pos_attuale}`")

                    if m["tipo"] == "Mezzo":
                        st.caption(f"🛣️ **{m.get('km_attuali', 0)} km** | Rev: {calcola_stato_scadenza(m.get('scadenza_revisione'))} | Ass: {calcola_stato_scadenza(m.get('scadenza_assicurazione'))} | Bollo: {calcola_stato_scadenza(m.get('scadenza_bollo'))}")
                    else:
                        st.caption(f"🔧 Ultima Manut: **{m.get('ultima_manutenzione') or 'N/D'}** | Prox Manut: {calcola_stato_scadenza(m.get('prossima_manutenzione'))}")

                with c_stato:
                    stato_badge = "🟢 Operativo" if m["stato"] == "Operativo" else ("🟠 In manutenzione" if m["stato"] == "In manutenzione" else "🔴 Fuori servizio")
                    st.markdown(f"**{stato_badge}**")
                    st.caption(f"Tipologia: {m['tipo']}")

        st.divider()
        col_sx, col_dx = st.columns(2)

        solo_veicoli = [m for m in mezzi if m["tipo"] == "Mezzo"]
        with col_sx:
            st.subheader("🛣️ Aggiorna Chilometri Mezzo")
            if solo_veicoli:
                opz_veicoli = {etichetta_mezzo(m): m for m in solo_veicoli}
                v_scelto_label = st.selectbox("Seleziona veicolo:", list(opz_veicoli.keys()), key="sel_km")
                v_obj = opz_veicoli[v_scelto_label]
                nuovi_km = st.number_input("Nuovo chilometraggio:", min_value=0, value=int(v_obj.get("km_attuali") or 0))
                if st.button("Salva Nuovi Km"):
                    supabase.table("mezzi_attrezzature").update({"km_attuali": nuovi_km}).eq("id", v_obj["id"]).execute()
                    st.success("Chilometri aggiornati!")
                    st.rerun()
            else:
                st.info("Nessun veicolo registrato.")

        with col_dx:
            st.subheader("⚠️ Segnala un Guasto o Anomalia")
            opz_tutti_mezzi = {f"[{m['tipo']}] {etichetta_mezzo(m)}": m for m in mezzi}
            with st.form("form_anomalia", clear_on_submit=True):
                m_anom_label = st.selectbox("Mezzo o Attrezzatura:", list(opz_tutti_mezzi.keys()), key="sel_anom")
                desc_anom = st.text_area("Descrizione del guasto riscontrato *")
                if st.form_submit_button("Invia Segnalazione Guasto", type="primary"):
                    if desc_anom:
                        supabase.table("anomalie_mezzi").insert({
                            "mezzo_id": opz_tutti_mezzi[m_anom_label]["id"],
                            "volontario_id": st.session_state.user.id,
                            "descrizione": desc_anom
                        }).execute()
                        st.warning("Guasto segnalato alla logistica!")
                        st.rerun()

        st.subheader("🔧 Guasti e Anomalie Segnalate")
        ids_mezzi_gruppo = [m["id"] for m in mezzi]
        anomalie_aperte = [a for a in anomalie if not a.get("risolta") and a.get("mezzo_id") in ids_mezzi_gruppo]
        if not anomalie_aperte:
            st.success("Nessun guasto aperto su mezzi e attrezzature.")
        else:
            mappa_nomi_mezzi = {m["id"]: etichetta_mezzo(m) for m in mezzi}
            for an in anomalie_aperte:
                c_an1, c_an2 = st.columns([4, 1])
                nome_mezzo = mappa_nomi_mezzi.get(an["mezzo_id"], "Elemento")
                c_an1.error(f"**{nome_mezzo}**: {an['descrizione']} *(Segnalato il {an['data_segnalazione'][:10]})*")
                if is_caposquadra:
                    if c_an2.button("Segna Risolto ✅", key=f"ris_{an['id']}"):
                        supabase.table("anomalie_mezzi").update({"risolta": True}).eq("id", an["id"]).execute()
                        st.rerun()
    else:
        st.info("Nessun mezzo o attrezzatura registrato per questo gruppo.")

# ==========================================
# 2B. ANAGRAFICA LOCALI E MAGAZZINI
# ==========================================
elif scelta == "Anagrafica Locali":
    st.header(f"🏢 Anagrafica Locali e Magazzini — {mio_gruppo}")

    locali_data = supabase.table("locali_sedi").select("*").eq("gruppo", mio_gruppo).order("nome_locale").execute().data

    # --- CREAZIONE E MODIFICA LOCALE (Superadmin, Admin, Coordinatore) ---
    if puo_mezzi_edit:
        col_l1, col_l2 = st.columns(2)
        with col_l1:
            with st.expander("➕ Aggiungi Nuovo Locale / Magazzino", expanded=False):
                with st.form("nuovo_locale_form", clear_on_submit=True):
                    lc1, lc2 = st.columns([2, 1])
                    nome_loc = lc1.text_input("Nome Locale * (es. Sede Centrale, Magazzino Via Roma)")
                    tipo_loc = lc2.selectbox("Tipologia", ["Sede Operativa", "Magazzino", "Autorimessa", "COC / Sala Radio", "Altro"])

                    ind_loc = st.text_input("Indirizzo / Ubicazione")
                    inv_loc = st.text_area("Cosa c'è al suo interno (Inventario / Scaffali / Materiale)")
                    
                    lc3, lc4 = st.columns(2)
                    pul_loc = lc3.date_input("Data Ultima Pulizia", value=date.today())
                    note_loc = lc4.text_input("Note accessi / Chiavi / Allarme")

                    if st.form_submit_button("Salva Locale", type="primary"):
                        if nome_loc:
                            supabase.table("locali_sedi").insert({
                                "gruppo": mio_gruppo,
                                "nome_locale": nome_loc.strip(),
                                "tipologia": tipo_loc,
                                "indirizzo": ind_loc.strip(),
                                "contenuto_inventario": inv_loc.strip(),
                                "ultima_pulizia": str(pul_loc) if pul_loc else None,
                                "note": note_loc.strip()
                            }).execute()
                            st.success(f"Locale '{nome_loc}' salvato!")
                            st.rerun()
                        else:
                            st.warning("Inserisci almeno il nome del locale.")

        if locali_data:
            with col_l2:
                with st.expander("✏️ Modifica Locale o Inventario", expanded=False):
                    opz_loc = {f"{l['nome_locale']} ({l.get('tipologia') or 'Locale'})": l for l in locali_data}
                    sel_loc_nome = st.selectbox("Scegli locale da modificare:", list(opz_loc.keys()))
                    l_edit = opz_loc[sel_loc_nome]

                    with st.form("modifica_locale_form"):
                        elc1, elc2 = st.columns([2, 1])
                        e_nome_l = elc1.text_input("Nome Locale", value=l_edit.get("nome_locale") or "")
                        tipi_l = ["Sede Operativa", "Magazzino", "Autorimessa", "COC / Sala Radio", "Altro"]
                        idx_tl = tipi_l.index(l_edit.get("tipologia")) if l_edit.get("tipologia") in tipi_l else 0
                        e_tipo_l = elc2.selectbox("Tipologia", tipi_l, index=idx_tl)

                        e_ind_l = st.text_input("Indirizzo / Ubicazione", value=l_edit.get("indirizzo") or "")
                        e_inv_l = st.text_area("Contenuto / Inventario interno", value=l_edit.get("contenuto_inventario") or "")

                        elc3, elc4 = st.columns(2)
                        val_pul = datetime.strptime(l_edit["ultima_pulizia"], "%Y-%m-%d").date() if l_edit.get("ultima_pulizia") else date.today()
                        e_pul_l = elc3.date_input("Data Ultima Pulizia", value=val_pul)
                        e_note_l = elc4.text_input("Note / Chiavi / Allarme", value=l_edit.get("note") or "")

                        if st.form_submit_button("Salva Modifiche", type="primary"):
                            supabase.table("locali_sedi").update({
                                "nome_locale": e_nome_l.strip(),
                                "tipologia": e_tipo_l,
                                "indirizzo": e_ind_l.strip(),
                                "contenuto_inventario": e_inv_l.strip(),
                                "ultima_pulizia": str(e_pul_l) if e_pul_l else None,
                                "note": e_note_l.strip()
                            }).eq("id", l_edit["id"]).execute()
                            st.success("Locale aggiornato!")
                            st.rerun()

                    if is_admin:
                        st.divider()
                        if st.button("🗑️ Elimina questo Locale", key="del_loc_btn"):
                            supabase.table("locali_sedi").delete().eq("id", l_edit["id"]).execute()
                            st.success("Locale eliminato.")
                            st.rerun()

    # --- ELENCO SCHEDE LOCALI, PULIZIE E SEGNALAZIONI ---
    if locali_data:
        for loc in locali_data:
            with st.container(border=True):
                c_l_sx, c_l_dx = st.columns([3.5, 1.5])

                with c_l_sx:
                    st.markdown(f"### 🏠 {loc['nome_locale']} (`{loc.get('tipologia') or 'Locale'}`)")
                    st.write(f"📍 **Indirizzo:** {loc.get('indirizzo') or 'Non specificato'}")
                    if loc.get("indirizzo"):
                        import urllib.parse
                        ind_url = urllib.parse.quote(loc["indirizzo"])
                        st.link_button("🗺️ Avvia Navigatore (Google Maps)", f"https://google.com{ind_url}")
                  
                    if loc.get("note"):
                        st.caption(f"🔑 Note / Accesso: {loc['note']}")

                    st.markdown("**📦 Materiale e Contenuto Interno:**")
                    if loc.get("contenuto_inventario"):
                        st.info(loc["contenuto_inventario"])
                    else:
                        st.write("*Nessun inventario inserito.*")

                    # Eventuali segnalazioni aperte sul locale
                    if loc.get("segnalazioni_aperte"):
                        st.error(f"⚠️ **Segnalazione attiva:** {loc['segnalazioni_aperte']}")

                with c_l_dx:
                    # Stato pulizia
                    ult_p = loc.get("ultima_pulizia")
                    if ult_p:
                        gg_pul = (date.today() - datetime.strptime(ult_p, "%Y-%m-%d").date()).days
                        colore_p = "🔴" if gg_pul > 30 else ("🟠" if gg_pul > 15 else "🟢")
                        st.markdown(f"**🧹 Ultima pulizia:**\n\n{colore_p} {ult_p} *({gg_pul} gg fa)*")
                    else:
                        st.markdown("**🧹 Ultima pulizia:**\n\n⚪ Mai registrata")

                    # Pulsante rapido accessibile a tutti i volontari
                    if st.button("🧹 Segna Pulito Oggi", key=f"pul_{loc['id']}", use_container_width=True):
                        supabase.table("locali_sedi").update({"ultima_pulizia": str(date.today())}).eq("id", loc["id"]).execute()
                        st.success("Pulizia registrata!")
                        st.rerun()

                    # Risolvi segnalazione (solo Admin / Coordinatore / Caposquadra)
                    if loc.get("segnalazioni_aperte") and is_caposquadra:
                        if st.button("✅ Chiudi Segnalazione", key=f"ris_loc_{loc['id']}", use_container_width=True):
                            supabase.table("locali_sedi").update({"segnalazioni_aperte": None}).eq("id", loc["id"]).execute()
                            st.rerun()

        st.divider()
        # Modulo segnalazione problema su un locale (accessibile a tutti i volontari)
        st.subheader("⚠️ Segnala un Problema su un Locale / Magazzino")
        opz_segn_loc = {l["nome_locale"]: l for l in locali_data}
        with st.form("form_segnalazione_locale", clear_on_submit=True):
            sl1, sl2 = st.columns([1.5, 3])
            loc_segn_nome = sl1.selectbox("Seleziona Locale:", list(opz_segn_loc.keys()))
            testo_segn = sl2.text_input("Cosa c'è da segnalare? * (es. Serratura bloccata, materiale in esaurimento, infiltrazione)")
            if st.form_submit_button("Invia Segnalazione", type="primary"):
                if testo_segn:
                    loc_obj = opz_segn_loc[loc_segn_nome]
                    vecchia_segn = loc_obj.get("segnalazioni_aperte")
                    nuova_segn = f"{vecchia_segn} | {testo_segn.strip()}" if vecchia_segn else testo_segn.strip()
                    supabase.table("locali_sedi").update({"segnalazioni_aperte": nuova_segn}).eq("id", loc_obj["id"]).execute()
                    st.warning("Segnalazione registrata!")
                    st.rerun()
    else:
        st.info(f"Nessun locale o magazzino registrato per il gruppo {mio_gruppo}.")

# ==========================================
# 3. MISSIONI OPERATIVE
# ==========================================
elif scelta == "Missioni":
    st.header(f"🚨 Gestione Missioni Operative — {mio_gruppo}")

    volontari_all = supabase.table("volontari").select("*").eq("gruppo", mio_gruppo).order("cognome").execute().data
    mezzi_all = supabase.table("mezzi_attrezzature").select("*").eq("gruppo", mio_gruppo).order("pos_gruppo").execute().data

    mappa_vol = {v["id"]: f"{v['cognome']} {v['nome']}" for v in volontari_all}
    opz_vol_nomi = {f"{v['cognome']} {v['nome']}": v["id"] for v in volontari_all}

    @st.dialog("Verifica Presenze Effettive - Chiusura Missione")
    def dialog_chiudi_missione(missione_obj):
        st.write(f"**Missione Programmata N° {missione_obj.get('numero_missione')} — {missione_obj['titolo']}**")
        st.info("Deseleziona eventuali volontari che non hanno partecipato. Solo ai presenti confermati verrà aggiornata la data di ultima attività.")
        
        ids_previsti = missione_obj.get("volontari_ids") or []
        confermati_ids = []
        
        if not ids_previsti:
            st.warning("Nessun volontario associato.")
        else:
            for vid in ids_previsti:
                nome_v = mappa_vol.get(vid, "Volontario")
                if st.checkbox(f"✅ {nome_v}", value=True, key=f"chk_close_{missione_obj['id']}_{vid}"):
                    confermati_ids.append(vid)

        note_chiusura = st.text_area("Note finali / Report di chiusura:", value=missione_obj.get("note_report") or "")

        if st.button("Conferma Presenze e Chiudi Missione", type="primary", use_container_width=True):
            data_rif = (missione_obj.get("data_fine") or missione_obj["data_inizio"])[:10]
            supabase.table("missioni_eventi").update({
                "stato_missione": "Chiuso",
                "volontari_ids": confermati_ids,
                "note_report": note_chiusura
            }).eq("id", missione_obj["id"]).execute()

            for vid in confermati_ids:
                supabase.table("volontari").update({"data_ultima_attivita": data_rif}).eq("id", vid).execute()

            st.success("Missione chiusa e presenze registrate!")
            st.rerun()

    if is_caposquadra:
        tab_ist, tab_prog = st.tabs(["⚡ Nuova Missione Istantanea (Emergenza)", "📋 Nuova Missione Programmata"])

        with tab_ist:
            with st.form("form_missione_istantanea", clear_on_submit=True):
                st.subheader("Registra Emergenza / Missione Istantanea")
                c1, c2 = st.columns(2)
                nome_ev = c1.text_input("Nome Evento / Emergenza *")
                luogo_ev = c2.text_input("Luogo / Comune *")

                c3, c4, c5, c6 = st.columns(4)
                d_ini = c3.date_input("Data Inizio", value=date.today())
                o_ini = c4.time_input("Ora Inizio", value=datetime.now().time())
                d_fin = c5.date_input("Data Fine", value=date.today())
                o_fin = c6.time_input("Ora Fine", value=datetime.now().time())

                tipo_att = st.text_input("Tipo di Attività Svolta *")
                vol_presenti_nomi = st.multiselect("Volontari Presenti *", list(opz_vol_nomi.keys()))
                note_ist = st.text_area("Note Operative")

                if st.form_submit_button("Salva Missione Istantanea", type="primary"):
                    if nome_ev and luogo_ev and tipo_att and vol_presenti_nomi:
                        ids_sel = [opz_vol_nomi[n] for n in vol_presenti_nomi]
                        supabase.table("missioni_eventi").insert({
                            "gruppo": mio_gruppo,
                            "titolo": nome_ev.strip(),
                            "tipo": "Emergenza",
                            "categoria_missione": "Istantanea",
                            "luogo": luogo_ev.strip(),
                            "data_inizio": str(d_ini),
                            "data_fine": str(d_fin),
                            "ora_inizio": str(o_ini)[:5],
                            "ora_fine": str(o_fin)[:5],
                            "tipo_attivita": tipo_att.strip(),
                            "caposquadra_id": st.session_state.user.id,
                            "volontari_ids": ids_sel,
                            "note_report": note_ist,
                            "stato_missione": "Chiuso"
                        }).execute()

                        for vid in ids_sel:
                            supabase.table("volontari").update({"data_ultima_attivita": str(d_fin)}).eq("id", vid).execute()

                        st.success("Missione istantanea registrata!")
                        st.rerun()
                    else:
                        st.warning("Compila Nome Evento, Luogo, Tipo Attività e seleziona i volontari.")

        with tab_prog:
            if not puo_missioni_prog:
                st.info("🔒 Solo Superadmin, Admin e Coordinatori possono creare Missioni Programmate.")
            else:
                res_num = supabase.rpc("prossimo_numero_missione", {"p_gruppo": mio_gruppo}).execute()
                num_prossimo = res_num.data if res_num.data else 1

                st.subheader(f"Pianifica Missione Programmata — N° {num_prossimo} ({mio_gruppo})")
                p_c1, p_c2 = st.columns(2)
                p_nome = p_c1.text_input("Nome Evento / Servizio *", key="prog_nome")
                p_luogo = p_c2.text_input("Luogo / Comune *", key="prog_luogo")

                p_c3, p_c4, p_c5, p_c6 = st.columns(4)
                p_d_ini = p_c3.date_input("Data Inizio", value=date.today(), key="prog_di")
                p_o_ini = p_c4.time_input("Ora Inizio", key="prog_oi")
                p_d_fin = p_c5.date_input("Data Fine", value=date.today(), key="prog_df")
                p_o_fin = p_c6.time_input("Ora Fine", key="prog_of")

                p_att = st.text_input("Tipo di Attività Prevista *", key="prog_att")

                capi_squadra = [v for v in volontari_all if v.get("ruolo") in ["superadmin", "admin", "coordinatore", "caposquadra"]]
                opz_capi = {f"{v['cognome']} {v['nome']} ({v['ruolo'].upper()})": v["id"] for v in capi_squadra}
                
                pc_sq1, pc_sq2 = st.columns([1, 2])
                p_capo_nome = pc_sq1.selectbox("Caposquadra Responsabile *", list(opz_capi.keys()) if opz_capi else ["Nessuno"])
                p_vol_nomi = pc_sq2.multiselect("Volontari Convocati *", list(opz_vol_nomi.keys()), key="prog_vols")

                lista_pos_disp = sorted(list(set([m.get("pos_gruppo") for m in mezzi_all if m.get("pos_gruppo")])))
                p_pos_scelti = st.multiselect("POS / Gruppi Attrezzature coinvolti", lista_pos_disp, key="prog_pos")

                autisti_assegnati = {}
                if p_pos_scelti:
                    veicoli_del_pos = [m for m in mezzi_all if m.get("pos_gruppo") in p_pos_scelti and m.get("tipo") == "Mezzo"]
                    if veicoli_del_pos:
                        st.markdown("**Assegnazione Autisti per i Veicoli dei POS selezionati:**")
                        opz_autisti = ["Nessun autista assegnato"] + (p_vol_nomi if p_vol_nomi else list(opz_vol_nomi.keys()))
                        for v_pos in veicoli_del_pos:
                            etichetta_v = f"{v_pos.get('targa') or v_pos.get('matricola') or 'N/D'} - {v_pos.get('marca') or ''} {v_pos.get('modello') or v_pos['nome']} ({v_pos.get('pos_gruppo')})"
                            autista_scelto = st.selectbox(f"Autista per {etichetta_v}:", opz_autisti, key=f"aut_{v_pos['id']}")
                            if autista_scelto != "Nessun autista assegnato":
                                autisti_assegnati[etichetta_v] = autista_scelto

                p_stato = st.radio("Stato Iniziale Missione:", ["Da fare", "Chiuso"], horizontal=True, key="prog_stato")
                p_note = st.text_area("Note / Disposizioni Operative", key="prog_note")

                if st.button("Salva Missione Programmata", type="primary"):
                    if p_nome and p_luogo and p_att and p_vol_nomi:
                        ids_convocati = [opz_vol_nomi[n] for n in p_vol_nomi]
                        capo_id = opz_capi.get(p_capo_nome)
                        
                        supabase.table("missioni_eventi").insert({
                            "gruppo": mio_gruppo,
                            "titolo": p_nome.strip(),
                            "tipo": "Missione Programmata",
                            "categoria_missione": "Programmata",
                            "numero_missione": num_prossimo,
                            "luogo": p_luogo.strip(),
                            "data_inizio": str(p_d_ini),
                            "data_fine": str(p_d_fin),
                            "ora_inizio": str(p_o_ini)[:5],
                            "ora_fine": str(p_o_fin)[:5],
                            "tipo_attivita": p_att.strip(),
                            "caposquadra_id": capo_id,
                            "volontari_ids": ids_convocati,
                            "pos_selezionati": p_pos_scelti,
                            "autisti_mezzi": autisti_assegnati,
                            "stato_missione": p_stato,
                            "note_report": p_note
                        }).execute()

                        if p_stato == "Chiuso":
                            for vid in ids_convocati:
                                supabase.table("volontari").update({"data_ultima_attivita": str(p_d_fin)}).eq("id", vid).execute()

                        st.success(f"Missione Programmata N° {num_prossimo} salvata!")
                        st.rerun()
                    else:
                        st.warning("Compila Nome Evento, Luogo, Tipo Attività e seleziona i volontari.")

    st.divider()
    st.subheader("📋 Registro Missioni")

    filtro_stato_m = st.radio("Filtra stato (le Istantanee sono sempre Chiuse):", ["Tutte", "Da fare", "Chiuso"], horizontal=True)
    missioni_reg = supabase.table("missioni_eventi").select("*").eq("gruppo", mio_gruppo).in_("categoria_missione", ["Istantanea", "Programmata"]).order("data_inizio", desc=True).execute().data

    if missioni_reg:
        for m_ev in missioni_reg:
            cat = m_ev.get("categoria_missione") or "Istantanea"
            stato_m_att = "Chiuso" if cat == "Istantanea" else (m_ev.get("stato_missione") or "Da fare")
            if filtro_stato_m != "Tutte" and stato_m_att != filtro_stato_m:
                continue

            num_txt = f"N° {m_ev['numero_missione']} — " if cat == "Programmata" and m_ev.get("numero_missione") else ""
            badge_stato = "🟡 DA FARE" if stato_m_att == "Da fare" else "🟢 CHIUSO"

            with st.container(border=True):
                col_m1, col_m2 = st.columns([4, 1.3])
                with col_m1:
                    st.markdown(f"### [{cat.upper()}] {num_txt}{m_ev['titolo']} — {badge_stato}")
                    orari_str = f" ({m_ev.get('ora_inizio') or '--:--'} - {m_ev.get('ora_fine') or '--:--'})"
                    st.write(f"📍 **Luogo:** {m_ev.get('luogo') or '-'} | 🗓️ **Dal:** {m_ev['data_inizio'][:10]} **al:** {(m_ev.get('data_fine') or m_ev['data_inizio'])[:10]}{orari_str}")
                    if m_ev.get("luogo"):
                        import urllib.parse
                        dest_url = urllib.parse.quote(m_ev["luogo"])
                        st.link_button("🗺️ Apri Navigatore", f"https://google.com{dest_url}")

                    st.write(f"🛠️ **Attività:** {m_ev.get('tipo_attivita') or '-'}")

                    if cat == "Programmata":
                        capo_nome = mappa_vol.get(m_ev.get("caposquadra_id"), "Non assegnato")
                        pos_str = ", ".join(m_ev.get("pos_selezionati") or []) or "Nessuno"
                        st.write(f"👮 **Caposquadra:** {capo_nome} | 🚒 **POS:** {pos_str}")
                        autisti_dict = m_ev.get("autisti_mezzi") or {}
                        if autisti_dict:
                            autisti_str = " | ".join([f"{mezzo}: **{autista}**" for mezzo, autista in autisti_dict.items()])
                            st.write(f"🔑 **Autisti:** {autisti_str}")

                    nomi_partecipanti = [mappa_vol.get(vid, "Volontario") for vid in (m_ev.get("volontari_ids") or [])]
                    st.write(f"👥 **Volontari ({len(nomi_partecipanti)}):** {', '.join(nomi_partecipanti) if nomi_partecipanti else 'Nessuno'}")

                    if m_ev.get("note_report"):
                        st.caption(f"📝 Note: {m_ev['note_report']}")

                with col_m2:
                    pdf_bytes = genera_pdf_missione(m_ev, mio_gruppo, mappa_vol, volontari_all)
                    nome_file_pdf = f"Missione_{mio_gruppo}_{m_ev['data_inizio'][:10]}_{m_ev['titolo'][:15].replace(' ', '_')}.pdf"
                    st.download_button(
                        label="📄 Scarica PDF",
                        data=pdf_bytes,
                        file_name=nome_file_pdf,
                        mime="application/pdf",
                        key=f"pdf_m_{m_ev['id']}",
                        use_container_width=True
                    )
                    if puo_missioni_prog and cat == "Programmata" and stato_m_att == "Da fare":
                        if st.button("✅ Chiudi e Verifica Presenze", key=f"close_btn_{m_ev['id']}", type="primary", use_container_width=True):
                            dialog_chiudi_missione(m_ev)
                    if is_admin:
                        if st.button("🗑️ Elimina", key=f"del_m_{m_ev['id']}", use_container_width=True):
                            supabase.table("missioni_eventi").delete().eq("id", m_ev["id"]).execute()
                            st.rerun()
    else:
        st.info("Nessuna missione registrata per questo gruppo.")

# ==========================================
# 4. CALENDARIO EVENTI E ADESIONI
# ==========================================
elif scelta == "Calendario Eventi":
    import calendar
    st.header(f"📅 Calendario Eventi e Disponibilità — {mio_gruppo}")

    volontari_cal = supabase.table("volontari").select("id, nome, cognome").eq("gruppo", mio_gruppo).execute().data
    mappa_nomi_cal = {v["id"]: f"{v['cognome']} {v['nome']}" for v in volontari_cal}
    mio_id = st.session_state.user.id

    if puo_calendario_edit:
        with st.expander("➕ Aggiungi Evento al Calendario", expanded=False):
            with st.form("nuovo_evento_cal", clear_on_submit=True):
                c1, c2, c3 = st.columns([2, 1, 1])
                titolo = c1.text_input("Titolo / Oggetto Evento *")
                tipo_ev = c2.selectbox("Tipologia", ["Esercitazione", "Riunione", "Manutenzione", "Corso / Formazione", "Altro"])
                luogo = c3.text_input("Luogo / Sede")

                c4, c5, c6, c7 = st.columns(4)
                d_inizio = c4.date_input("Data Inizio", value=date.today())
                o_inizio = c5.time_input("Ora Inizio", value=datetime.now().time())
                d_fine = c6.date_input("Data Fine", value=date.today())
                o_fine = c7.time_input("Ora Fine", value=datetime.now().time())

                note = st.text_area("Descrizione / Note per i volontari")
                if st.form_submit_button("Pubblica sul Calendario", type="primary"):
                    if titolo:
                        supabase.table("missioni_eventi").insert({
                            "gruppo": mio_gruppo,
                            "titolo": titolo.strip(),
                            "tipo": tipo_ev,
                            "categoria_missione": "Evento",
                            "data_inizio": str(d_inizio),
                            "data_fine": str(d_fine),
                            "ora_inizio": str(o_inizio)[:5],
                            "ora_fine": str(o_fine)[:5],
                            "luogo": luogo.strip(),
                            "note_report": note,
                            "stato_missione": "Da fare"
                        }).execute()
                        st.success("Evento pubblicato!")
                        st.rerun()

        with st.expander("📤 Importa Eventi da File CSV (Excel)", expanded=False):
            st.write(f"Carica un file CSV (separatore `;` o `,`) per pianificare più eventi contemporaneamente nel calendario di **{mio_gruppo}**.")

            modello_ev_csv = (
                "titolo;tipo;data_inizio;ora_inizio;data_fine;ora_fine;luogo;note\n"
                "Esercitazione Idrogeologica;Esercitazione;2027-03-15;08:30;2027-03-15;13:00;Parco Comunale, Vizzolo;Portare DPI completi\n"
                "Riunione Operativa Mensile;Riunione;2027-03-25;21:00;2027-03-25;23:00;Sede Protezione Civile;Ordine del giorno: turni estivi\n"
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 Scarica Modello CSV Eventi",
                data=modello_ev_csv,
                file_name="modello_importazione_eventi.csv",
                mime="text/csv"
            )

            file_ev_csv = st.file_uploader("Carica il file CSV compilato", type=["csv"], key="upload_csv_eventi")
            if file_ev_csv is not None:
                try:
                    try:
                        df_ev = pd.read_csv(file_ev_csv, sep=None, engine="python", dtype=str, encoding="utf-8-sig").fillna("")
                    except UnicodeDecodeError:
                        file_ev_csv.seek(0)
                        df_ev = pd.read_csv(file_ev_csv, sep=None, engine="python", dtype=str, encoding="latin-1").fillna("")

                    st.write("Anteprima eventi rilevati:", df_ev[["titolo", "tipo", "data_inizio", "ora_inizio", "luogo"]].head())

                    if st.button("🚀 Avvia Importazione Eventi", type="primary"):
                        importati_ev = 0
                        errori_ev = []
                        tipi_validi = ["Esercitazione", "Riunione", "Manutenzione", "Corso / Formazione", "Altro"]

                        for idx, row in df_ev.iterrows():
                            titolo_r = row.get("titolo", "").strip()
                            d_ini_r = row.get("data_inizio", "").strip()

                            if not (titolo_r and d_ini_r):
                                errori_ev.append(f"Riga {idx+2}: titolo o data_inizio mancanti.")
                                continue

                            tipo_r = row.get("tipo", "Altro").strip()
                            if tipo_r not in tipi_validi:
                                tipo_r = "Altro"

                            d_fin_r = row.get("data_fine", "").strip() or d_ini_r
                            o_ini_r = row.get("ora_inizio", "").strip()[:5] or None
                            o_fin_r = row.get("ora_fine", "").strip()[:5] or None

                            try:
                                supabase.table("missioni_eventi").insert({
                                    "gruppo": mio_gruppo,
                                    "titolo": titolo_r,
                                    "tipo": tipo_r,
                                    "categoria_missione": "Evento",
                                    "data_inizio": d_ini_r,
                                    "data_fine": d_fin_r,
                                    "ora_inizio": o_ini_r,
                                    "ora_fine": o_fin_r,
                                    "luogo": row.get("luogo", "").strip(),
                                    "note_report": row.get("note", "").strip(),
                                    "stato_missione": "Da fare"
                                }).execute()
                                importati_ev += 1
                            except Exception as ex_ev:
                                errori_ev.append(f"Riga {idx+2} ({titolo_r}): {ex_ev}")

                        st.success(f"Importati {importati_ev} eventi nel calendario di {mio_gruppo}!")
                        if errori_ev:
                            st.warning("Alcune righe non sono state importate:")
                            for err in errori_ev:
                                st.write(f"- {err}")
                        if importati_ev > 0:
                            st.rerun()
                except Exception as e_ev:
                    st.error(f"Errore lettura CSV: {e_ev}")

    eventi_cal = supabase.table("missioni_eventi").select("*").eq("gruppo", mio_gruppo).order("data_inizio", desc=False).execute().data

    mesi_italiano = [
        "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"
    ]

    if "cal_mese" not in st.session_state:
        st.session_state.cal_mese = date.today().month
    if "cal_anno" not in st.session_state:
        st.session_state.cal_anno = date.today().year

    # Riga 1: Selettori Mese e Anno (comodi su mobile)
    sel1, sel2 = st.columns([2, 1])
    mese_sel = sel1.selectbox(
        "Mese",
        mesi_italiano,
        index=st.session_state.cal_mese - 1,
        label_visibility="collapsed"
    )
    if mesi_italiano.index(mese_sel) + 1 != st.session_state.cal_mese:
        st.session_state.cal_mese = mesi_italiano.index(mese_sel) + 1
        st.rerun()

    anno_sel = sel2.number_input(
        "Anno",
        min_value=2024,
        max_value=2035,
        value=st.session_state.cal_anno,
        step=1,
        label_visibility="collapsed"
    )
    if anno_sel != st.session_state.cal_anno:
        st.session_state.cal_anno = anno_sel
        st.rerun()

    # Riga 2: Frecce Indietro / Oggi / Avanti
    b_prev, b_oggi, b_next = st.columns(3)
    if b_prev.button("◀ Prec.", use_container_width=True):
        if st.session_state.cal_mese == 1:
            st.session_state.cal_mese = 12
            st.session_state.cal_anno -= 1
        else:
            st.session_state.cal_mese -= 1
        st.rerun()

    if b_oggi.button("Oggi", use_container_width=True):
        st.session_state.cal_mese = date.today().month
        st.session_state.cal_anno = date.today().year
        st.rerun()

    if b_next.button("Succ. ▶", use_container_width=True):
        if st.session_state.cal_mese == 12:
            st.session_state.cal_mese = 1
            st.session_state.cal_anno += 1
        else:
            st.session_state.cal_mese += 1
        st.rerun()

    mese_cal_num = st.session_state.cal_mese
    anno_cal_num = st.session_state.cal_anno
    mese_cal_nome = mesi_italiano[mese_cal_num - 1]

    st.subheader(f"🗓️ {mese_cal_nome} {anno_cal_num}")
    st.caption("🔴 Emergenza • 🟡 Programmata • 🔵 Evento")

    # Costruisce la griglia CSS responsive (perfetta su telefono e PC)
    giorni_sett = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"]
    html_grid = """
    <style>
    .cal-grid {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 4px;
        margin-bottom: 12px;
    }
    .cal-head {
        text-align: center;
        font-weight: bold;
        background: #1e293b;
        color: white;
        padding: 6px 2px;
        border-radius: 6px;
        font-size: 0.78rem;
    }
    .cal-cell {
        min-height: 54px;
        background: white;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 4px 2px;
        text-align: center;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: space-between;
    }
    .cal-empty {
        min-height: 54px;
        background: #f1f5f9;
        border-radius: 6px;
    }
    .cal-today {
        border: 2px solid #2563eb;
        background: #eff6ff;
    }
    .cal-num {
        font-weight: bold;
        font-size: 0.85rem;
        color: #0f172a;
    }
    .cal-dots {
        font-size: 0.7rem;
        line-height: 1.1;
        word-break: break-all;
    }
    </style>
    <div class="cal-grid">
    """

    for g_nome in giorni_sett:
        html_grid += f'<div class="cal-head">{g_nome}</div>'

    cal_matrix = calendar.monthcalendar(anno_cal_num, mese_cal_num)
    oggi = date.today()

    for settimana in cal_matrix:
        for giorno_num in settimana:
            if giorno_num == 0:
                html_grid += '<div class="cal-empty"></div>'
            else:
                data_cella = date(anno_cal_num, mese_cal_num, giorno_num)
                classe_oggi = " cal-today" if data_cella == oggi else ""
                pallini = ""
                for ev in eventi_cal:
                    d_ini = datetime.strptime(ev["data_inizio"][:10], "%Y-%m-%d").date()
                    d_fin = datetime.strptime((ev.get("data_fine") or ev["data_inizio"])[:10], "%Y-%m-%d").date()
                    if d_ini <= data_cella <= d_fin:
                        cat = ev.get("categoria_missione") or "Evento"
                        pallini += "🔴" if cat == "Istantanea" else ("🟡" if cat == "Programmata" else "🔵")

                html_grid += f'<div class="cal-cell{classe_oggi}"><div class="cal-num">{giorno_num}</div><div class="cal-dots">{pallini}</div></div>'

    html_grid += "</div>"
    st.markdown(html_grid, unsafe_allow_html=True)

    st.divider()

    st.subheader(f"📋 Dettagli e Adesioni — {mese_cal_nome} {anno_cal_num}")

    primo_giorno_mese = date(anno_cal_num, mese_cal_num, 1)
    ultimo_giorno_mese = date(anno_cal_num, mese_cal_num, calendar.monthrange(anno_cal_num, mese_cal_num)[1])

    eventi_del_mese = []
    for ev in eventi_cal:
        d_ini = datetime.strptime(ev["data_inizio"][:10], "%Y-%m-%d").date()
        d_fin = datetime.strptime((ev.get("data_fine") or ev["data_inizio"])[:10], "%Y-%m-%d").date()
        if d_ini <= ultimo_giorno_mese and d_fin >= primo_giorno_mese:
            eventi_del_mese.append(ev)

    if eventi_del_mese:
        for ev in eventi_del_mese:
            cat = ev.get("categoria_missione") or "Evento"
            num_p = f"N° {ev['numero_missione']} — " if ev.get("numero_missione") else ""
            if ev.get("ora_inizio") and ev.get("ora_fine"):
                ora_txt = f" ({ev['ora_inizio'][:5]} - {ev['ora_fine'][:5]})"
            elif ev.get("ora_inizio"):
                ora_txt = f" ore {ev['ora_inizio'][:5]}"
            else:
                ora_txt = ""

            data_ev_fine = (ev.get("data_fine") or ev["data_inizio"])[:10]

            presenti_ids = list(ev.get("adesioni_presenti") or [])
            assenti_ids = list(ev.get("adesioni_assenti") or [])

            if cat == "Programmata":
                for vid in (ev.get("volontari_ids") or []):
                    if vid not in presenti_ids and vid not in assenti_ids:
                        presenti_ids.append(vid)

            with st.container(border=True):
                col_e1, col_e2 = st.columns([3.5, 1.5])

                with col_e1:
                    st.markdown(f"### [{ev['tipo']}] {num_p}{ev['titolo']}")
                    st.write(f"📍 **Luogo:** {ev.get('luogo') or 'Sede / Da definire'} | 🗓️ **Dal:** {ev['data_inizio'][:10]}{ora_txt} **al:** {data_ev_fine}")
                    if ev.get("luogo"):
                        import urllib.parse
                        dest_url = urllib.parse.quote(ev["luogo"])
                        st.link_button("🗺️ Apri Navigatore", f"https://google.com{dest_url}")

                   
                    if ev.get("note_report"):
                        st.write(f"📝 *Note:* {ev['note_report']}")

                    nomi_pres = [mappa_nomi_cal.get(uid, "Volontario") for uid in presenti_ids]
                    nomi_ass = [mappa_nomi_cal.get(uid, "Volontario") for uid in assenti_ids]

                    st.markdown(f"🟢 **Presenti ({len(nomi_pres)}):** {', '.join(nomi_pres) if nomi_pres else 'Nessuna conferma ancora'}")
                    if nomi_ass:
                        st.caption(f"🔴 Assenti ({len(nomi_ass)}): {', '.join(nomi_ass)}")

                with col_e2:
                    st.markdown("**La tua disponibilità:**")
                    if mio_id in presenti_ids:
                        st.success("Sei segnato PRESENTE")
                    elif mio_id in assenti_ids:
                        st.error("Sei segnato ASSENTE")
                    else:
                        st.info("In attesa di risposta")

                    b_pres, b_ass = st.columns(2)
                    if b_pres.button("✅ Ci sono", key=f"pres_{ev['id']}", use_container_width=True):
                        if mio_id not in presenti_ids:
                            presenti_ids.append(mio_id)
                        if mio_id in assenti_ids:
                            assenti_ids.remove(mio_id)
                        supabase.table("missioni_eventi").update({
                            "adesioni_presenti": presenti_ids,
                            "adesioni_assenti": assenti_ids
                        }).eq("id", ev["id"]).execute()
                        st.rerun()

                    if b_ass.button("❌ Assente", key=f"ass_{ev['id']}", use_container_width=True):
                        if mio_id not in assenti_ids:
                            assenti_ids.append(mio_id)
                        if mio_id in presenti_ids:
                            presenti_ids.remove(mio_id)
                        supabase.table("missioni_eventi").update({
                            "adesioni_presenti": presenti_ids,
                            "adesioni_assenti": assenti_ids
                        }).eq("id", ev["id"]).execute()
                        st.rerun()

                    if is_admin:
                        st.divider()
                        if st.button("🗑️ Elimina", key=f"del_ev_{ev['id']}", use_container_width=True):
                            supabase.table("missioni_eventi").delete().eq("id", ev["id"]).execute()
                            st.rerun()
    else:
        st.info(f"Nessun evento o missione in programma per {mese_cal_nome} {anno_cal_num}.")

# ==========================================
# 5. GRAFICI E REPORT (Superadmin, Admin, Segreteria, Coordinatore)
# ==========================================
elif scelta == "Grafici e Report" and puo_report:
    st.header(f"📊 Report Interventi e Presenze — {mio_gruppo}")

    vol_all = supabase.table("volontari").select("*").eq("gruppo", mio_gruppo).order("cognome").execute().data
    ev_all = supabase.table("missioni_eventi").select("*").eq("gruppo", mio_gruppo).execute().data

    missioni_chiuse = [
        e for e in ev_all
        if (e.get("stato_missione") or "Chiuso") == "Chiuso"
        and e.get("categoria_missione") in ["Istantanea", "Programmata"]
    ]

    anni_disp = sorted(list(set([int(e["data_inizio"][:4]) for e in missioni_chiuse if e.get("data_inizio")] + [date.today().year])), reverse=True)
    mesi_lista = [
        "Tutto l'anno", "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"
    ]

    f1, f2 = st.columns(2)
    anno_scelto = f1.selectbox("Seleziona Anno:", anni_disp)
    mese_scelto_nome = f2.selectbox("Seleziona Periodo / Mese:", mesi_lista)
    mese_num = mesi_lista.index(mese_scelto_nome)

    missioni_filtrate = []
    for m in missioni_chiuse:
        d_str = m.get("data_inizio")
        if not d_str:
            continue
        dt = datetime.strptime(d_str[:10], "%Y-%m-%d").date()
        if dt.year == anno_scelto:
            if mese_num == 0 or dt.month == mese_num:
                missioni_filtrate.append(m)

    def calcola_ore_missione(m):
        try:
            d1 = datetime.strptime(m["data_inizio"][:10], "%Y-%m-%d").date()
            d2 = datetime.strptime((m.get("data_fine") or m["data_inizio"])[:10], "%Y-%m-%d").date()
            o1 = datetime.strptime((m.get("ora_inizio") or "00:00")[:5], "%H:%M").time()
            o2 = datetime.strptime((m.get("ora_fine") or "00:00")[:5], "%H:%M").time()
            diff = (datetime.combine(d2, o2) - datetime.combine(d1, o1)).total_seconds() / 3600.0
            return round(max(diff, 0.0), 1)
        except Exception:
            return 0.0

    tot_interventi = len(missioni_filtrate)
    tot_istantanee = len([m for m in missioni_filtrate if m.get("categoria_missione") == "Istantanea"])
    tot_programmate = len([m for m in missioni_filtrate if m.get("categoria_missione") == "Programmata"])
    tot_ore_uomo = sum(calcola_ore_missione(m) * len(m.get("volontari_ids") or []) for m in missioni_filtrate)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Interventi ({mese_scelto_nome})", tot_interventi)
    c2.metric("Emergenze (Istantanee)", tot_istantanee)
    c3.metric("Missioni Programmate", tot_programmate)
    c4.metric("Ore Uomo Erogate", f"{tot_ore_uomo:.1f} h")

    st.divider()

    if mese_num == 0:
        st.subheader(f"📈 Andamento Mensile Interventi — Anno {anno_scelto}")
        conteggio_mesi = {mesi_lista[i]: 0 for i in range(1, 13)}
        for m in missioni_filtrate:
            mese_idx = int(m["data_inizio"][5:7])
            conteggio_mesi[mesi_lista[mese_idx]] += 1
        df_mesi = pd.DataFrame({"Mese": list(conteggio_mesi.keys()), "Interventi": list(conteggio_mesi.values())}).set_index("Mese")
        st.bar_chart(df_mesi)
    else:
        st.subheader(f"📊 Tipologia Attività — {mese_scelto_nome} {anno_scelto}")
        if missioni_filtrate:
            attivita_list = [m.get("tipo_attivita") or "Non specificata" for m in missioni_filtrate]
            st.bar_chart(pd.Series(attivita_list).value_counts())
        else:
            st.info("Nessun intervento registrato in questo mese.")

    st.divider()
    st.subheader(f"🗓️ Calendario Presenze Volontari ({mese_scelto_nome} {anno_scelto})")

    if vol_all:
        righe_presenze = []
        for v in vol_all:
            vid = v["id"]
            riga = {"Volontario": f"{v['cognome']} {v['nome']}"}
            presenze_tot = 0
            ore_tot = 0.0

            if mese_num == 0:
                for m_idx in range(1, 13):
                    nome_col = mesi_lista[m_idx][:3]
                    count_m = 0
                    for m in missioni_filtrate:
                        if int(m["data_inizio"][5:7]) == m_idx and vid in (m.get("volontari_ids") or []):
                            count_m += 1
                            presenze_tot += 1
                            ore_tot += calcola_ore_missione(m)
                    riga[nome_col] = count_m if count_m > 0 else "-"
            else:
                import calendar
                giorni_nel_mese = calendar.monthrange(anno_scelto, mese_num)[1]
                giorni_presente = set()
                for m in missioni_filtrate:
                    if vid in (m.get("volontari_ids") or []):
                        gg = int(m["data_inizio"][8:10])
                        giorni_presente.add(gg)
                        presenze_tot += 1
                        ore_tot += calcola_ore_missione(m)

                for g in range(1, giorni_nel_mese + 1):
                    riga[f"{g:02d}"] = "✅" if g in giorni_presente else ""

            riga["Tot. Presenze"] = presenze_tot
            riga["Tot. Ore"] = f"{ore_tot:.1f} h"
            righe_presenze.append(riga)

        df_presenze = pd.DataFrame(righe_presenze)
        st.dataframe(df_presenze, use_container_width=True, hide_index=True)

        csv_data = df_presenze.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            label="📥 Scarica Calendario Presenze (Excel / CSV)",
            data=csv_data,
            file_name=f"presenze_{mio_gruppo.lower()}_{anno_scelto}_{mese_scelto_nome.lower().replace(' ', '_')}.csv",
            mime="text/csv"
        )
    else:
        st.info("Nessun volontario presente in questo gruppo.")
