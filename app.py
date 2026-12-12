import streamlit as st
from supabase import create_client, Client
import pandas as pd
from datetime import datetime, date

st.set_page_config(page_title="Gestionale Protezione Civile", page_icon="🛡️", layout="wide")

@st.cache_resource
def init_connection() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_connection()

if "user" not in st.session_state:
    st.session_state.user = None
if "profilo" not in st.session_state:
    st.session_state.profilo = None

def carica_profilo(user_id):
    res = supabase.table("volontari").select("*").eq("id", user_id).execute()
    if res.data:
        return res.data[0]
    return {"nome": "Utente", "cognome": "", "ruolo": "volontario"}

def calcola_stato_scadenza(data_str):
    if not data_str:
        return "Non impostata"
    giorni = (datetime.strptime(data_str, "%Y-%m-%d").date() - date.today()).days
    if giorni < 0:
        return f"🔴 SCADUTA ({data_str})"
    elif giorni <= 30:
        return f"🟠 Tra {giorni} gg ({data_str})"
    return f"🟢 Valida ({data_str})"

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
                    # Aggiunge il dominio interno se non presente
                    login_email = nome_utente.strip().lower()
                    if "@" not in login_email:
                        login_email = f"{login_email}@pc.local"

                    res = supabase.auth.sign_in_with_password({"email": login_email, "password": password})
                    st.session_state.user = res.user
                    st.session_state.profilo = carica_profilo(res.user.id)
                    st.rerun()
                except Exception:
                    st.error("Nome utente o password non validi.")
    st.stop()

# --- AREA RISERVATA ---
profilo = st.session_state.profilo
ruolo = profilo.get("ruolo", "volontario")
is_admin = ruolo == "admin"
is_caposquadra = ruolo in ["admin", "caposquadra"]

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

# ==========================================
# 1. ANAGRAFICA VOLONTARI
# ==========================================
if scelta == "Anagrafica Volontari":
    st.header("👥 Anagrafica Volontari, Documenti e Attestati")
    
    # Funzione di supporto per caricare le foto su Supabase Storage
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

    if is_admin:
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            with st.expander("➕ Registra Nuovo Volontario", expanded=False):
                with st.form("nuovo_volontario", clear_on_submit=True):
                    st.markdown("**Credenziali e Ruolo**")
                    c1, c2, c3 = st.columns(3)
                    username_nuovo = c1.text_input("Nome Utente * (es. mario.rossi)")
                    pwd_temp = c2.text_input("Password * (min. 6 car.)", type="password")
                    ruolo_nuovo = c3.selectbox("Livello Accesso", ["volontario", "caposquadra", "admin"])

                    st.markdown("**Dati Anagrafici**")
                    c4, c5, c6 = st.columns(3)
                    nome = c4.text_input("Nome *")
                    cognome = c5.text_input("Cognome *")
                    cf = c6.text_input("Codice Fiscale").upper()

                    c7, c8, c9 = st.columns(3)
                    d_nascita = c7.date_input("Data di Nascita", value=None, min_value=date(1940, 1, 1), max_value=date.today())
                    l_nascita = c8.text_input("Luogo di Nascita")
                    tel = c9.text_input("Telefono")

                    indirizzo = st.text_input("Indirizzo di Residenza (Via, Civico, CAP, Città)")

                    st.markdown("**Patente e Documenti (Foto)**")
                    cp1, cp2 = st.columns(2)
                    cat_patente = cp1.text_input("Categoria Patente (es. B, C, DE)")
                    scad_patente = cp2.date_input("Scadenza Patente", value=None)

                    cf1, cf2 = st.columns(2)
                    file_patente = cf1.file_uploader("Foto Patente (JPG/PNG)", type=["jpg", "jpeg", "png"])
                    file_ci = cf2.file_uploader("Foto Carta d'Identità (JPG/PNG)", type=["jpg", "jpeg", "png"])

                    st.markdown("**Dati Sanitari e Operativi**")
                    c10, c11 = st.columns([1, 2])
                    sangue = c10.text_input("Gruppo Sanguigno (es. 0+)")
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
                                res_id = supabase.rpc("crea_account_volontario", {
                                    "p_username": username_nuovo.strip().lower(),
                                    "p_password": pwd_temp,
                                    "p_nome": nome.strip(),
                                    "p_cognome": cognome.strip(),
                                    "p_cf": cf.strip(),
                                    "p_data_nascita": str(d_nascita) if d_nascita else None,
                                    "p_luogo_nascita": l_nascita.strip(),
                                    "p_indirizzo": indirizzo.strip(),
                                    "p_telefono": tel.strip(),
                                    "p_ruolo": ruolo_nuovo,
                                    "p_sangue": sangue.strip(),
                                    "p_allergie": allergie.strip(),
                                    "p_stato": stato_op,
                                    "p_ultima_attivita": str(d_ult_att) if d_ult_att else str(date.today())
                                }).execute()
                                
                                nuovo_vol_id = res_id.data
                                path_pat = carica_documento_storage(file_patente, nuovo_vol_id, "patente")
                                path_ci = carica_documento_storage(file_ci, nuovo_vol_id, "ci")
                                
                                supabase.table("volontari").update({
                                    "categoria_patente": cat_patente.strip().upper(),
                                    "scadenza_patente": str(scad_patente) if scad_patente else None,
                                    "foto_patente_path": path_pat,
                                    "foto_ci_path": path_ci
                                }).eq("id", nuovo_vol_id).execute()

                                st.success(f"Account e documenti salvati per {nome} {cognome}!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Errore: {e}")

    volontari_data = supabase.table("volontari").select("*").order("cognome").execute().data
    attestati_data = supabase.table("attestati").select("*").order("data_scadenza").execute().data

    if volontari_data:
        if is_admin:
            with col_btn2:
                with st.expander("✏️ Modifica o Elimina Volontario", expanded=False):
                    opz_mod = {f"{v['cognome']} {v['nome']} ({v.get('username') or 'Admin'})": v for v in volontari_data}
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
                        m_file_pat = mcf1.file_uploader("Aggiorna Foto Patente (opzionale)", type=["jpg", "jpeg", "png"], key="mod_pat")
                        m_file_ci = mcf2.file_uploader("Aggiorna Foto Carta d'Identità (opzionale)", type=["jpg", "jpeg", "png"], key="mod_ci")

                        mc7, mc8, mc9 = st.columns([1, 1, 2])
                        ruoli_lista = ["volontario", "caposquadra", "admin"]
                        idx_ruolo = ruoli_lista.index(v_mod.get("ruolo")) if v_mod.get("ruolo") in ruoli_lista else 0
                        m_ruolo = mc7.selectbox("Livello Accesso", ruoli_lista, index=idx_ruolo)
                        m_sangue = mc8.text_input("Gruppo Sanguigno", value=v_mod.get("gruppo_sanguigno") or "")
                        m_allergie = mc9.text_input("Allergie / Intolleranze", value=v_mod.get("allergie_intolleranze") or "")

                        mc10, mc11 = st.columns(2)
                        stati_lista = ["Attivo", "Sospeso", "Inattivo"]
                        idx_stato = stati_lista.index(v_mod.get("stato_operativo")) if v_mod.get("stato_operativo") in stati_lista else 0
                        m_stato = mc10.selectbox("Stato Attuale", stati_lista, index=idx_stato)
                        val_ua = datetime.strptime(v_mod["data_ultima_attivita"], "%Y-%m-%d").date() if v_mod.get("data_ultima_attivita") else date.today()
                        m_ult_att = mc11.date_input("Data Ultima Attività", value=val_ua)
                        
                        if st.form_submit_button("Salva Modifiche", type="primary"):
                            aggiornamenti = {
                                "nome": m_nome.strip(),
                                "cognome": m_cognome.strip(),
                                "codice_fiscale": m_cf.strip(),
                                "data_nascita": str(m_dnascita) if m_dnascita else None,
                                "luogo_nascita": m_lnascita.strip(),
                                "indirizzo_residenza": m_indirizzo.strip(),
                                "telefono": m_tel.strip(),
                                "categoria_patente": m_cat_pat.strip().upper(),
                                "scadenza_patente": str(m_scad_pat) if m_scad_pat else None,
                                "ruolo": m_ruolo,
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

                    if v_mod["id"] != st.session_state.user.id:
                        st.divider()
                        st.markdown("⚠️ **Zona Pericolosa**")
                        conferma_del = st.checkbox(f"Confermo di voler eliminare definitivamente {v_mod['nome']} {v_mod['cognome']} e il suo account", key="chk_del_vol")
                        if st.button("🗑️ Elimina Volontario Definitivamente", disabled=not conferma_del):
                            try:
                                supabase.rpc("elimina_volontario_completo", {"p_volontario_id": v_mod["id"]}).execute()
                                st.success("Volontario eliminato dal sistema.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Errore eliminazione: {e}")

        righe = []
        for v in volontari_data:
            puo_vedere_sensibili = is_caposquadra or (v["id"] == st.session_state.user.id)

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

            note_sanitarie = "🔒 Riservato"
            indirizzo_vis = "🔒 Riservato"
            cf_vis = "🔒 Riservato"
            nascita_vis = "🔒 Riservato"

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

        opzioni_vol = {f"{v['cognome']} {v['nome']}": v for v in volontari_data}
        vol_scelto_nome = st.selectbox("Seleziona un volontario per visualizzare Documenti (Foto) e Corsi:", list(opzioni_vol.keys()))
        vol_scelto = opzioni_vol[vol_scelto_nome]
        vol_scelto_id = vol_scelto["id"]

        if is_caposquadra or (vol_scelto_id == st.session_state.user.id):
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

        att_vol = [a for a in attestati_data if a["volontario_id"] == vol_scelto_id]
        if not att_vol:
            st.info("Nessun attestato registrato per questo volontario.")
        else:
            for a in att_vol:
                col_a, col_b = st.columns([4, 1])
                col_a.write(f"**{a['nome_corso']}** — {calcola_stato_scadenza(a.get('data_scadenza'))}")
                if is_admin:
                    if col_b.button("Elimina", key=f"del_att_{a['id']}"):
                        supabase.table("attestati").delete().eq("id", a["id"]).execute()
                        st.rerun()

# ==========================================
# 2. MEZZI E ATTREZZATURE
# ==========================================
elif scelta == "Mezzi e Attrezzature":
    st.header("🚒 Mezzi e Attrezzature")
    
    # Aggiunta nuovo mezzo (Admin e Caposquadra)
    if is_caposquadra:
        with st.expander("➕ Aggiungi Nuovo Mezzo o Attrezzatura"):
            with st.form("nuovo_mezzo", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                nome_m = c1.text_input("Nome Mezzo / Attrezzatura * (es. Pick-up Hilux)")
                targa = c2.text_input("Targa / Matricola").upper()
                tipo_m = c3.selectbox("Tipo", ["Veicolo", "Attrezzatura", "Motopompa", "Gruppo Elettrogeno", "Altro"])
                
                c4, c5, c6, c7 = st.columns(4)
                km = c4.number_input("Km / Ore attuali", min_value=0, step=10)
                scad_rev = c5.date_input("Scadenza Revisione", value=None)
                scad_ass = c6.date_input("Scadenza Assicurazione", value=None)
                stato_m = c7.selectbox("Stato", ["Operativo", "In manutenzione", "Fuori servizio"])
                
                if st.form_submit_button("Salva Mezzo", type="primary"):
                    if nome_m:
                        supabase.table("mezzi_attrezzature").insert({
                            "nome": nome_m, "targa_matricola": targa, "tipo": tipo_m,
                            "km_attuali": km,
                            "scadenza_revisione": str(scad_rev) if scad_rev else None,
                            "scadenza_assicurazione": str(scad_ass) if scad_ass else None,
                            "stato": stato_m
                        }).execute()
                        st.success("Mezzo registrato!")
                        st.rerun()

    mezzi = supabase.table("mezzi_attrezzature").select("*").order("nome").execute().data
    anomalie = supabase.table("anomalie_mezzi").select("*").order("data_segnalazione", desc=True).execute().data

    if mezzi:
        righe_mezzi = []
        for m in mezzi:
            righe_mezzi.append({
                "Mezzo / Attrezzatura": m["nome"],
                "Targa/Matr.": m.get("targa_matricola") or "-",
                "Tipo": m["tipo"],
                "Km / Ore": m.get("km_attuali", 0),
                "Revisione": calcola_stato_scadenza(m.get("scadenza_revisione")),
                "Assicurazione": calcola_stato_scadenza(m.get("scadenza_assicurazione")),
                "Stato": m["stato"]
            })
        st.dataframe(pd.DataFrame(righe_mezzi), use_container_width=True, hide_index=True)

        st.divider()
        col_sx, col_dx = st.columns(2)

        with col_sx:
            st.subheader("🛣️ Aggiorna Chilometri / Ore")
            opz_mezzi = {f"{m['nome']} ({m.get('targa_matricola') or 'Senza targa'})": m for m in mezzi}
            m_scelto_label = st.selectbox("Seleziona mezzo:", list(opz_mezzi.keys()), key="sel_km")
            m_obj = opz_mezzi[m_scelto_label]
            nuovi_km = st.number_input("Nuovo chilometraggio / ore:", min_value=0, value=int(m_obj.get("km_attuali") or 0))
            if st.button("Aggiorna Km"):
                supabase.table("mezzi_attrezzature").update({"km_attuali": nuovi_km}).eq("id", m_obj["id"]).execute()
                st.success("Chilometri aggiornati!")
                st.rerun()

        with col_dx:
            st.subheader("⚠️ Segnala un'Anomalia o Guasto")
            with st.form("form_anomalia", clear_on_submit=True):
                m_anom_label = st.selectbox("Mezzo interessato:", list(opz_mezzi.keys()), key="sel_anom")
                desc_anom = st.text_area("Descrizione del problema riscontrato *")
                if st.form_submit_button("Invia Segnalazione", type="primary"):
                    if desc_anom:
                        supabase.table("anomalie_mezzi").insert({
                            "mezzo_id": opz_mezzi[m_anom_label]["id"],
                            "volontario_id": st.session_state.user.id,
                            "descrizione": desc_anom
                        }).execute()
                        st.warning("Anomalia segnalata alla logistica!")
                        st.rerun()

        st.subheader("🔧 Registro Anomalie Segnalate")
        anomalie_aperte = [a for a in anomalie if not a.get("risolta")]
        if not anomalie_aperte:
            st.success("Nessuna anomalia aperta sui mezzi.")
        else:
            mappa_nomi_mezzi = {m["id"]: m["nome"] for m in mezzi}
            for an in anomalie_aperte:
                c_an1, c_an2 = st.columns([4, 1])
                nome_mezzo = mappa_nomi_mezzi.get(an["mezzo_id"], "Mezzo")
                c_an1.error(f"**{nome_mezzo}**: {an['descrizione']} *(Segnalata il {an['data_segnalazione'][:10]})*")
                if is_caposquadra:
                    if c_an2.button("Segna Risolta ✅", key=f"ris_{an['id']}"):
                        supabase.table("anomalie_mezzi").update({"risolta": True}).eq("id", an["id"]).execute()
                        st.rerun()
    else:
        st.info("Nessun mezzo registrato. Usa il pulsante qui sopra per inserire il primo veicolo o attrezzatura.")

elif scelta in ["Missioni", "Calendario Eventi"]:
    is_solo_missioni = (scelta == "Missioni")
    st.header("🚨 Gestione Missioni Operative" if is_solo_missioni else "📅 Calendario Eventi e Storico")

    if is_caposquadra:
        with st.expander("➕ Registra Nuova Missione / Evento"):
            with st.form("nuovo_evento", clear_on_submit=True):
                c1, c2 = st.columns([2, 1])
                titolo = c1.text_input("Titolo / Oggetto *")
                tipi_disp = ["Emergenza"] if is_solo_missioni else ["Emergenza", "Esercitazione", "Manutenzione", "Riunione", "Altro"]
                tipo_ev = c2.selectbox("Tipologia", tipi_disp)

                c3, c4, c5 = st.columns(3)
                d_inizio = c3.date_input("Data Inizio", value=date.today())
                d_fine = c4.date_input("Data Fine", value=date.today())
                luogo = c5.text_input("Luogo / Comune")

                note = st.text_area("Note operative / Report intervento")
                if st.form_submit_button("Salva nel Registro", type="primary"):
                    if titolo:
                        supabase.table("missioni_eventi").insert({
                            "titolo": titolo,
                            "tipo": tipo_ev,
                            "data_inizio": str(d_inizio),
                            "data_fine": str(d_fine),
                            "luogo": luogo,
                            "note_report": note
                        }).execute()
                        st.success("Registrazione salvata!")
                        st.rerun()

    query = supabase.table("missioni_eventi").select("*").order("data_inizio", desc=True)
    if is_solo_missioni:
        query = query.eq("tipo", "Emergenza")
    eventi = query.execute().data

    if eventi:
        for ev in eventi:
            with st.container(border=True):
                col_e1, col_e2 = st.columns([4, 1])
                col_e1.markdown(f"### [{ev['tipo']}] {ev['titolo']}")
                col_e1.write(f"📍 **Luogo:** {ev.get('luogo') or 'Non specificato'} | 🗓️ **Dal:** {ev['data_inizio'][:10]} **al:** {(ev.get('data_fine') or ev['data_inizio'])[:10]}")
                if ev.get("note_report"):
                    col_e1.write(f"📝 *Note:* {ev['note_report']}")
                if is_admin:
                    if col_e2.button("Elimina", key=f"del_ev_{ev['id']}"):
                        supabase.table("missioni_eventi").delete().eq("id", ev["id"]).execute()
                        st.rerun()
    else:
        st.info("Nessuna attività registrata al momento.")

elif scelta == "Grafici e Report":
    st.header("📊 Riepilogo Operativo e Statistiche")

    vol = supabase.table("volontari").select("*").execute().data
    mez = supabase.table("mezzi_attrezzature").select("*").execute().data
    ev = supabase.table("missioni_eventi").select("*").execute().data
    anom = supabase.table("anomalie_mezzi").select("*").eq("risolta", False).execute().data

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Totale Volontari", len(vol))
    m2.metric("Mezzi / Attrezzature", len(mez))
    m3.metric("Eventi / Missioni", len(ev))
    m4.metric("Anomalie Aperte", len(anom))

    st.divider()
    g1, g2 = st.columns(2)

    with g1:
        st.subheader("Attività per Tipologia")
        if ev:
            df_ev = pd.DataFrame(ev)
            conteggio_tipi = df_ev["tipo"].value_counts()
            st.bar_chart(conteggio_tipi)
        else:
            st.info("Inserisci missioni o eventi per vedere il grafico.")

    with g2:
        st.subheader("Chilometraggio / Ore per Mezzo")
        if mez:
            df_mez = pd.DataFrame(mez)[["nome", "km_attuali"]].set_index("nome")
            st.bar_chart(df_mez)
        else:
            st.info("Inserisci mezzi per vedere il grafico.")

