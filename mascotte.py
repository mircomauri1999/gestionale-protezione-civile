import streamlit as st
from datetime import date

def mostra_mascotte_assistente(sezione, ruolo_utente, nome_utente="Volontario", gruppo_attivo="Vizzolo"):
    oggi = date.today()
    is_natale = (oggi.month == 12 and oggi.day >= 8) or (oggi.month == 1 and oggi.day <= 6)
    natale_js = "true" if is_natale else "false"

    faq_per_sezione = {
        "Anagrafica Volontari": {
            "intro": f"Bau {nome_utente}! Sono Proteo, l'unità cinofila di {gruppo_attivo}. Ti serve una zampa nell'Anagrafica?",
            "domande": [
                ("👤 Come aggiungo un volontario?", "Admin e Segreteria possono usare '➕ Registra Nuovo Volontario' oppure caricare un file Excel/CSV dal pannello '📤 Importa Volontari da File CSV'."),
                ("🔑 Password dimenticata?", "Ogni utente può cambiarla dal menu laterale ('🔑 Cambia Password'). Gli Admin possono reimpostarla da '✏️ Modifica o Gestisci Volontario'."),
                ("📄 Dove vedo Patenti e Corsi?", "Seleziona il nome del volontario nel menu a tendina sotto la tabella principale per visualizzare foto documenti e attestati.")
            ]
        },
        "Mezzi e Attrezzature": {
            "intro": f"Bau! Qui controlliamo i mezzi di {gruppo_attivo}. Occhio alle scadenze in alto!",
            "domande": [
                ("🛣️ Come aggiorno i chilometri?", "Scorri in fondo alla pagina sotto le schede dei veicoli, usa '🛣️ Aggiorna Chilometri Mezzo' e clicca su Salva."),
                ("⚠️ Come segnalo un guasto?", "In basso a destra trovi '⚠️ Segnala un Guasto o Anomalia'. Capisquadra e Coordinatori possono poi chiuderlo con 'Segna Risolto ✅'."),
                ("📤 Posso importare mezzi da Excel?", "Sì! Superadmin, Admin e Coordinatori trovano il pannello '📤 Importa Mezzi / Attrezzature da File CSV' in alto.")
            ]
        },
        "Anagrafica Locali": {
            "intro": f"Sedi e Magazzini di {gruppo_attivo}. Controlliamo inventario e pulizie!",
            "domande": [
                ("🧹 Come segno che ho pulito?", "Tocca il pulsante '🧹 Segna Pulito Oggi' direttamente sulla scheda del magazzino: aggiorna subito la data!"),
                ("🗺️ Come raggiungo un magazzino?", "Clicca su '🗺️ Avvia Navigatore (Google Maps)' sotto l'indirizzo del locale per aprire il percorso sul telefono."),
                ("⚠️ Come segnalo un problema?", "Usa il modulo '⚠️ Segnala un Problema su un Locale' in fondo alla pagina (es. materiale finito o serrature).")
            ]
        },
        "Missioni": {
            "intro": f"Registro Missioni di {gruppo_attivo}. Puoi anche stampare i rapportini in PDF!",
            "domande": [
                ("🚨 Istantanea vs Programmata?", "Istantanea = Emergenza immediata (già chiusa). Programmata = Servizio pianificato con N° progressivo, POS e Autisti."),
                ("✅ Come chiudo una Programmata?", "Coordinatori e Admin cliccano su '✅ Chiudi e Verifica Presenze': si apre il popup per confermare chi era presente."),
                ("📄 Come stampo il rapportino?", "Clicca su '📄 Scarica PDF' su qualsiasi missione per ottenere il foglio ufficiale A4 con elenco presenti e spazio firme.")
            ]
        },
        "Calendario Eventi": {
            "intro": f"Calendario di {gruppo_attivo}! Usa le frecce o i menu per sfogliare i mesi.",
            "domande": [
                ("✅ Come confermo la presenza?", "Guarda gli eventi sotto la griglia del mese e tocca '✅ Ci sono' o '❌ Assente' nel riquadro a destra."),
                ("🗺️ Dove si svolge l'evento?", "Tocca '🗺️ Apri Navigatore' sotto l'indirizzo dell'evento per avviare Google Maps."),
                ("📤 Posso caricare più eventi insieme?", "Sì, usa '📤 Importa Eventi da File CSV' in alto per caricare l'intero calendario annuale da Excel.")
            ]
        },
        "Grafici e Report": {
            "intro": f"Area Statistiche e Presenze di {gruppo_attivo}.",
            "domande": [
                ("📅 Come vedo il singolo mese?", "Usa il menu 'Seleziona Periodo / Mese' in alto per passare dalla vista annuale al calendario giornaliero (1-31)."),
                ("📥 Come esporto in Excel?", "Sotto la tabella presenze trovi il pulsante '📥 Scarica Calendario Presenze (Excel / CSV)' già pronto con il calcolo delle ore.")
            ]
        }
    }
    dati_sez = faq_per_sezione.get(sezione, {
        "intro": f"Bau {nome_utente}! Cliccami se ti serve aiuto.",
        "domande": [("📖 Come mi muovo nell'app?", "Tocca '📖 MENU' in alto a sinistra per cambiare sezione.")]
    })

    if ruolo_utente == "superadmin":
        dati_sez["domande"].append(("🌐 Come cambio Comune/Gruppo?", "Apri '📖 MENU' in alto a sinistra e usa il selettore blu '🌐 Gruppo Operativo Attivo' in cima alla barra."))

    msg_intro = dati_sez["intro"].replace('"', '\\"')
    bottoni_html = ""
    for q_txt, a_txt in dati_sez["domande"]:
        q_clean = q_txt.replace('"', '&quot;')
        a_clean = a_txt.replace('"', '&quot;')
        bottoni_html += f'<button class="pc-q" data-a="{a_clean}" style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px 8px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a;">{q_clean}</button>'

    codice_html = f"""
    <script>
    (function() {{
      const doc = window.parent.document;
      const isNatale = {natale_js};
      const msgPagina = "{msg_intro}";

      const oldBox = doc.getElementById('pc-mascotte-3d-wrapper');
      if (oldBox) oldBox.remove();

      const wrapper = doc.createElement('div');
      wrapper.id = 'pc-mascotte-3d-wrapper';
      wrapper.style.cssText = 'position:fixed; bottom:16px; right:16px; z-index:999999; display:flex; flex-direction:column; align-items:flex-end; font-family:sans-serif; pointer-events:none;';

      const bubble = doc.createElement('div');
      bubble.style.cssText = 'background:white; color:#0f172a; border:2px solid #1e3a8a; border-left:6px solid #facc15; border-radius:14px; padding:12px 14px; width:275px; max-width:84vw; box-shadow:0 10px 25px rgba(0,0,0,0.22); margin-bottom:8px; pointer-events:auto; display:none; font-size:0.85rem; line-height:1.35;';

      bubble.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <strong style="color:#1e3a8a;">🐕 Proteo — Unità Cinofila PC {"🎅" if is_natale else ""}</strong>
          <button id="pc-close-btn" style="background:none; border:none; font-weight:bold; cursor:pointer; color:#64748b; font-size:1rem;">✕</button>
        </div>
        <div id="pc-msg-box" style="margin-bottom:10px; color:#334155; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0;">${{msgPagina}}</div>
        <div style="font-size:0.72rem; font-weight:bold; color:#64748b; margin-bottom:5px;">Chiedi a Proteo:</div>
        <div style="display:flex; flex-direction:column; gap:5px;">
          {bottoni_html}
        </div>
      `;

      const avatarContainer = doc.createElement('div');
      avatarContainer.style.cssText = 'position:relative; width:88px; height:88px; pointer-events:auto; cursor:pointer; touch-action:none; transition: transform 0.2s;';

      const badge = doc.createElement('div');
      badge.innerText = '?';
      badge.style.cssText = 'position:absolute; top:0px; right:0px; background:#facc15; color:#1e3a8a; font-weight:bold; font-size:0.8rem; width:22px; height:22px; border-radius:50%; display:flex; align-items:center; justify-content:center; border:2px solid #1e3a8a; box-shadow:0 2px 4px rgba(0,0,0,0.25); z-index:2;';
      const cappelloSvg = isNatale
        ? `<path d="M32 34 C32 12, 68 12, 72 34 Z" fill="#dc2626" stroke="#991b1b" stroke-width="2"/>
           <circle cx="74" cy="28" r="6" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>
           <rect x="28" y="30" width="44" height="8" rx="4" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>`
        : `<path d="M30 34 C30 16, 70 16, 70 34 Z" fill="#1e3a8a" stroke="#0f172a" stroke-width="2"/>
           <rect x="26" y="31" width="48" height="5" rx="2.5" fill="#facc15" stroke="#1e3a8a" stroke-width="1.5"/>`;

      const dogBox = doc.createElement('div');
      dogBox.style.cssText = 'width:88px; height:88px; filter:drop-shadow(0 5px 8px rgba(15,23,42,0.3));';
      dogBox.innerHTML = `
        <svg viewBox="0 0 100 100" width="88" height="88" xmlns="http://w3.org">
          <style>
            @keyframes wag {{ 0%, 100% {{ transform: rotate(-12deg); }} 50% {{ transform: rotate(18deg); }} }}
            @keyframes floatDog {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-4px); }} }}
            .tail {{ transform-origin: 72px 72px; animation: wag 0.45s ease-in-out infinite; }}
            .dog-body {{ animation: floatDog 2.2s ease-in-out infinite; }}
          </style>
          <circle cx="50" cy="52" r="44" fill="#eff6ff" stroke="#1e3a8a" stroke-width="3"/>
          <g class="dog-body">
            <path class="tail" d="M70 72 Q86 60 82 48" stroke="#d97706" stroke-width="7" stroke-linecap="round" fill="none"/>
            <path d="M26 88 C26 66, 74 66, 74 88 Z" fill="#facc15" stroke="#1e3a8a" stroke-width="2.5"/>
            <rect x="35" y="72" width="6" height="16" fill="#1e3a8a"/>
            <rect x="59" y="72" width="6" height="16" fill="#1e3a8a"/>
            <rect x="34" y="61" width="32" height="7" rx="3.5" fill="#1e3a8a"/>
            <circle cx="50" cy="69" r="4.5" fill="#facc15" stroke="#1e3a8a" stroke-width="1.5"/>
            <ellipse cx="27" cy="46" rx="7" ry="14" transform="rotate(15 27 46)" fill="#92400e" stroke="#451a03" stroke-width="2"/>
            <ellipse cx="73" cy="46" rx="7" ry="14" transform="rotate(-15 73 46)" fill="#92400e" stroke="#451a03" stroke-width="2"/>
            <circle cx="50" cy="44" r="20" fill="#fbbf24" stroke="#b45309" stroke-width="2"/>
            <ellipse cx="50" cy="50" rx="11" ry="8.5" fill="#fef3c7"/>
            <ellipse cx="50" cy="46" rx="4.5" ry="3.2" fill="#0f172a"/>
            <path d="M44 53 Q50 58 56 53" stroke="#0f172a" stroke-width="2" fill="none" stroke-linecap="round"/>
            <path d="M48 55 Q50 61 52 55" fill="#f43f5e"/>
            <circle cx="42" cy="39" r="3.2" fill="#0f172a"/>
            <circle cx="41" cy="38" r="1.1" fill="#ffffff"/>
            <circle cx="58" cy="39" r="3.2" fill="#0f172a"/>
            <circle cx="57" cy="38" r="1.1" fill="#ffffff"/>
            ${{cappelloSvg}}
          </g>
        </svg>
      `;

      avatarContainer.appendChild(dogBox);
      avatarContainer.appendChild(badge);
      wrapper.appendChild(bubble);
      wrapper.appendChild(avatarContainer);
      doc.body.appendChild(wrapper);

      bubble.querySelector('#pc-close-btn').onclick = () => {{ bubble.style.display = 'none'; }};
      bubble.querySelectorAll('.pc-q').forEach(b => {{
        b.onclick = () => {{
          const box = bubble.querySelector('#pc-msg-box');
          box.innerText = b.getAttribute('data-a');
          box.style.background = '#fefce8';
          box.style.borderColor = '#facc15';
        }};
      }});

      let isDragging = false, hasMoved = false, startX, startY, origR, origB, rotazione = 0;

      avatarContainer.addEventListener('pointerdown', (e) => {{
        isDragging = true; hasMoved = false;
        startX = e.clientX; startY = e.clientY;
        const r = wrapper.getBoundingClientRect();
        origR = window.parent.innerWidth - r.right;
        origB = window.parent.innerHeight - r.bottom;
      }});
      window.parent.addEventListener('pointermove', (e) => {{
        if (!isDragging) return;
        const dx = e.clientX - startX, dy = e.clientY - startY;
        if (Math.abs(dx) > 4 || Math.abs(dy) > 4) hasMoved = true;
        wrapper.style.right = Math.max(5, origR - dx) + 'px';
        wrapper.style.bottom = Math.max(5, origB - dy) + 'px';
      }});
      window.parent.addEventListener('pointerup', () => {{
        if (isDragging && !hasMoved) {{
          bubble.style.display = (bubble.style.display === 'none') ? 'block' : 'none';
          rotazione += 360;
          dogBox.style.transition = 'transform 0.5s ease';
          dogBox.style.transform = `rotate(${{rotazione}}deg)`;
        }}
        isDragging = false;
      }});
    }})();
    </script>
    """
    st.components.v1.html(codice_html, height=0)
