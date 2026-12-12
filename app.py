import streamlit as st
from supabase import create_client, Client
import pandas as pd
from datetime import datetime, date

st.set_page_config(page_title="Gestionale Protezione Civile", page_icon="🛡️", layout="wide")

# Connessione a Supabase tramite Secrets
@st.cache_resource
def init_connection() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_connection()

# Gestione Sessione
if "user" not in st.session_state:
    st.session_state.user = None
if "profilo" not in st.session_state:
    st.session_state.profilo = None

def carica_profilo(user_id):
    res = supabase.table("volontari").select("*").eq("id", user_id).execute()
    if res.data:
        return res.data[0]
    return {"nome": "Utente", "cognome": "", "ruolo": "volontario"}

# --- SCHERMATA DI LOGIN ---
if st.session_state.user is None:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.title("🛡️ Protezione Civile")
        st.subheader("Accesso Gestionale Volontari")
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Accedi", use_container_width=True, type="primary")
            if submit:
                try:
                    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
                    st.session_state.user = res.user
                    st.session_state.profilo = carica_profilo(res.user.id)
                    st.rerun()
                except Exception as e:
                    st.error("Credenziali non valide o errore di connessione.")
    st.stop()

# --- AREA RISERVATA ---
profilo = st.session_state.profilo
ruolo = profilo.get("ruolo", "volontario")
is_admin = ruolo == "admin"
is_caposquadra = ruolo in ["admin", "caposquadra"]

# Menu Laterale
with st.sidebar:
    st.title("🛡️ Gestionale PC")
    st.info(f"**{profilo.get('nome', '')} {profilo.get('cognome', '')}**\n\nLivello: `{ruolo.upper()}`")
    
    voci_menu = ["Anagrafica Volontari", "Mezzi e Attrezzature", "Missioni", "Calendario Eventi"]
    if is_caposquadra:
        voci_menu.append("Grafici e Report")
        
    scelta = st.radio("Navigazione", voci_menu)
    st.divider()
    if st.button("Esci (Logout)", use_container_width=True):
        supabase.auth.sign_out()
        st.session_state.user = None
        st.session_state.profilo = None
        st.rerun()

# --- SEZIONE 1: ANAGRAFICA VOLONTARI ---
if scelta == "Anagrafica Volontari":
    st.header("👥 Anagrafica Volontari e Attestati")
    
    # Modulo inserimento (Solo Admin)
    if is_admin:
        with st.expander("➕ Aggiungi Nuovo Volontario", expanded=False):
            with st.form("nuovo_volontario", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                nome = c1.text_input("Nome *")
                cognome = c2.text_input("Cognome *")
                cf = c3.text_input("Codice Fiscale").upper()
                
                c4, c5, c6 = st.columns(3)
                tel = c4.text_input("Telefono")
                mail = c5.text_input("Email")
                ruolo_nuovo = c6.selectbox("Livello Accesso", ["volontario", "caposquadra", "admin"])
                
                c7, c8 = st.columns([1, 2])
                sangue = c7.text_input("Gruppo Sanguigno (es. 0+)")
                allergie = c8.text_input("Allergie / Intolleranze")
                
                if st.form_submit_button("Salva Scheda Volontario", type="primary"):
                    if nome and cognome:
                        supabase.table("volontari").insert({
                            "nome": nome, "cognome": cognome, "codice_fiscale": cf,
                            "telefono": tel, "email": mail, "ruolo": ruolo_nuovo,
                            "gruppo_sanguigno": sangue, "allergie_intolleranze": allergie
                        }).execute()
                        st.success(f"Volontario {nome} {cognome} salvato!")
                        st.rerun()
                    else:
                        st.warning("Nome e Cognome sono obbligatori.")

    # Caricamento dati dal database
    volontari_data = supabase.table("volontari").select("*").order("cognome").execute().data
    attestati_data = supabase.table("attestati").select("*").order("data_scadenza").execute().data

    if volontari_data:
        # Tabella riepilogativa con protezione privacy sulle allergie
        righe = []
        for v in volontari_data:
            puo_vedere_sanitari = is_caposquadra or (v["id"] == st.session_state.user.id)
            note_sanitarie = "🔒 Riservato"
            if puo_vedere_sanitari:
                all_txt = v.get("allergie_intolleranze") or "Nessuna"
                gr_txt = f" (Gr. {v['gruppo_sanguigno']})" if v.get("gruppo_sanguigno") else ""
                note_sanitarie = f"{all_txt}{gr_txt}"
                
            righe.append({
                "Cognome": v["cognome"],
                "Nome": v["nome"],
                "Ruolo": v["ruolo"].upper(),
                "Telefono": v.get("telefono") or "-",
                "Allergie / Dati Sanitari": note_sanitarie
            })
        st.dataframe(pd.DataFrame(righe), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("🎓 Gestione Corsi e Attestati")
        
        opzioni_vol = {f"{v['cognome']} {v['nome']}": v["id"] for v in volontari_data}
        vol_scelto_nome = st.selectbox("Seleziona un volontario per vedere o aggiungere corsi:", list(opzioni_vol.keys()))
        vol_scelto_id = opzioni_vol[vol_scelto_nome]

        # Aggiunta corso (Solo Admin)
        if is_admin:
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

        # Elenco attestati del volontario selezionato
        att_vol = [a for a in attestati_data if a["volontario_id"] == vol_scelto_id]
        if not att_vol:
            st.info("Nessun attestato registrato per questo volontario.")
        else:
            for a in att_vol:
                col_a, col_b = st.columns([4, 1])
                scad_str = a.get("data_scadenza")
                stato_msg = "Nessuna scadenza"
                if scad_str:
                    giorni = (datetime.strptime(scad_str, "%Y-%m-%d").date() - date.today()).days
                    if giorni < 0:
                        stato_msg = f"🔴 SCADUTO il {scad_str}"
                    elif giorni <= 30:
                        stato_msg = f"🟠 In scadenza tra {giorni} giorni ({scad_str})"
                    else:
                        stato_msg = f"🟢 Valido fino al {scad_str}"
                col_a.write(f"**{a['nome_corso']}** — {stato_msg}")
                if is_admin:
                    if col_b.button("Elimina", key=f"del_att_{a['id']}"):
                        supabase.table("attestati").delete().eq("id", a["id"]).execute()
                        st.rerun()

elif scelta == "Mezzi e Attrezzature":
    st.header("🚒 Mezzi e Attrezzature")
    st.info("Modulo pronto per essere attivato nel prossimo passaggio.")

elif scelta == "Missioni":
    st.header("🚨 Missioni Operative")
    st.info("Modulo pronto per essere attivato nel prossimo passaggio.")

elif scelta == "Calendario Eventi":
    st.header("📅 Calendario Eventi e Storico")
    st.info("Modulo pronto per essere attivato nel prossimo passaggio.")

elif scelta == "Grafici e Report":
    st.header("📊 Grafici e Report")
    st.info("Modulo pronto per essere attivato nel prossimo passaggio.")
