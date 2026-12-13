import streamlit as st
from datetime import date

def mostra_mascotte_assistente(sezione, ruolo_utente, nome_utente="Volontario", gruppo_attivo="Vizzolo"):
    oggi = date.today()
    is_natale = (oggi.month == 12 and oggi.day >= 8) or (oggi.month == 1 and oggi.day <= 6)
    natale_js = "true" if is_natale else "false"

    # Domande e risposte contestuali per ogni singola sezione dell'app
    faq_per_sezione = {
        "Anagrafica Volontari": {
            "intro": f"Ciao {nome_utente}! Sei nell'Anagrafica di {gruppo_attivo}. Hai bisogno di aiuto?",
            "domande": [
                ("👤 Come aggiungo un volontario?", "Admin e Segreteria possono usare '➕ Registra Nuovo Volontario' oppure caricare un file Excel/CSV dal pannello '📤 Importa Volontari da File CSV'."),
                ("🔑 Ho dimenticato la password?", "Ogni utente può cambiarla dal menu laterale ('🔑 Cambia Password'). Gli Admin possono reimpostarla da '✏️ Modifica o Gestisci Volontario'."),
                ("📄 Dove vedo Patenti e Corsi?", "Seleziona il nome del volontario nel menu a tendina sotto la tabella principale per visualizzare foto documenti e attestati.")
            ]
        },
        "Mezzi e Attrezzature": {
            "intro": f"Sezione Mezzi di {gruppo_attivo}! Ricorda di controllare le scadenze in alto.",
            "domande": [
                ("🛣️ Come aggiorno i chilometri?", "Scorri in fondo alla pagina sotto le schede dei veicoli, usa '🛣️ Aggiorna Chilometri Mezzo' e clicca su Salva."),
                ("⚠️ Come segnalo un guasto?", "In basso a destra trovi '⚠️ Segnala un Guasto o Anomalia'. Capisquadra e Coordinatori possono poi chiuderlo con 'Segna Risolto ✅'."),
                ("📤 Posso importare mezzi da Excel?", "Sì! Superadmin, Admin e Coordinatori trovano il pannello '📤 Importa Mezzi / Attrezzature da File CSV' in alto.")
            ]
        },
        "Anagrafica Locali": {
            "intro": f"Sedi e Magazzini di {gruppo_attivo}. Qui tieni sotto controllo inventario e pulizie!",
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
        "intro": f"Ciao {nome_utente}! Cliccami se hai bisogno di aiuto.",
        "domande": [("📖 Come mi muovo nell'app?", "Tocca '📖 MENU' in alto a sinistra per cambiare sezione.")]
    })

    if ruolo_utente == "superadmin":
        dati_sez["domande"].append(("🌐 Come cambio Comune/Gruppo?", "Apri '📖 MENU' in alto a sinistra e usa il selettore blu '🌐 Gruppo Operativo Attivo' in cima alla barra."))

    msg_intro = dati_sez["intro"].replace('"', '\\"')
    bottoni_html = ""
    for q_txt, a_txt in dati_sez["domande"]:
        q_clean = q_txt.replace('"', '&quot;')
        a_clean = a_txt.replace('"', '&quot;')
        bottoni_html += f'<button class="pc-q" data-a="{a_clean}" style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px 8px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a; transition:0.2s;">{q_clean}</button>'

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
          <strong style="color:#1e3a8a;">🛡️ Assistente PC { "🎅" if is_natale else "" }</strong>
          <button id="pc-close-btn" style="background:none; border:none; font-weight:bold; cursor:pointer; color:#64748b; font-size:1rem;">✕</button>
        </div>
        <div id="pc-msg-box" style="margin-bottom:10px; color:#334155; background:#f8fafc; padding:8px; border-radius:8px; border:1px solid #e2e8f0;">${{msgPagina}}</div>
        <div style="font-size:0.72rem; font-weight:bold; color:#64748b; margin-bottom:5px;">Domande rapide per questa pagina:</div>
        <div style="display:flex; flex-direction:column; gap:5px;">
          {bottoni_html}
        </div>
      `;

      const avatarContainer = doc.createElement('div');
      avatarContainer.style.cssText = 'position:relative; width:82px; height:82px; pointer-events:auto; cursor:pointer; touch-action:none;';

      const badge = doc.createElement('div');
      badge.innerText = '?';
      badge.style.cssText = 'position:absolute; top:2px; right:2px; background:#facc15; color:#1e3a8a; font-weight:bold; font-size:0.75rem; width:20px; height:20px; border-radius:50%; display:flex; align-items:center; justify-content:center; border:2px solid #1e3a8a; box-shadow:0 2px 4px rgba(0,0,0,0.2);';

      const canvas = doc.createElement('canvas');
      canvas.width = 164;
      canvas.height = 164;
      canvas.style.cssText = 'width:82px; height:82px; filter:drop-shadow(0 6px 10px rgba(15,23,42,0.35));';

      avatarContainer.appendChild(canvas);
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

      let isDragging = false, hasMoved = false, startX, startY, origR, origB, spinExtra = 0;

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
          spinExtra += Math.PI * 2;
        }}
        isDragging = false;
      }});

      const ctx = canvas.getContext('2d');
      let start = performance.now();
      function animate(now) {{
        if (!doc.getElementById('pc-mascotte-3d-wrapper')) return;
        const t = (now - start) / 1000;
        spinExtra *= 0.92;
        const ang = Math.sin(t * 1.2) * 0.55 + spinExtra;
        const fy = Math.sin(t * 3) * 6;
        const saluto = Math.sin(t * 6) * 11;
        const dond = Math.sin(t * 3) * 3;
        const parti = [
          {{ x: -10, y: 42, z: 0, r: 7.5, col: '#1e3a8a' }},
          {{ x: 10, y: 42, z: 0, r: 7.5, col: '#1e3a8a' }},
          {{ x: -10, y: 55, z: 0, r: 7, col: '#1e3a8a' }},
          {{ x: 10, y: 55, z: 0, r: 7, col: '#1e3a8a' }},
          {{ x: -11, y: 65, z: 5, r: 8, col: '#0f172a' }},
          {{ x: 11, y: 65, z: 5, r: 8, col: '#0f172a' }},
          {{ x: 0, y: 28, z: 0, r: 17, col: '#1e3a8a' }},
          {{ x: 0, y: 24, z: 0, r: 17.5, col: '#0f172a' }},
          {{ x: 0, y: 14, z: 0, r: 19, col: '#facc15' }},
          {{ x: -7, y: 4, z: 0, r: 15, col: '#facc15' }},
          {{ x: 7, y: 4, z: 0, r: 15, col: '#facc15' }},
          {{ x: -9, y: 9, z: 14, r: 5.5, col: '#1e3a8a' }},
          {{ x: 9, y: 9, z: 14, r: 5.5, col: '#1e3a8a' }},
          {{ x: -9, y: 9, z: -14, r: 5.5, col: '#1e3a8a' }},
          {{ x: 9, y: 9, z: -14, r: 5.5, col: '#1e3a8a' }},
          {{ x: -21, y: 2, z: 0, r: 7.5, col: '#facc15' }},
          {{ x: -24, y: 14, z: 2, r: 6.5, col: '#facc15' }},
          {{ x: -25, y: 25, z: 6, r: 5.5, col: '#fed7aa' }},
          {{ x: -26, y: 18, z: 11, r: 4.5, col: '#0f172a' }},
          {{ x: 21, y: 1, z: 2, r: 7.5, col: '#facc15' }},
          {{ x: 28, y: -9 + saluto * 0.4, z: 6, r: 6.5, col: '#facc15' }},
          {{ x: 33, y: -21 + saluto, z: 10, r: 6, col: '#fed7aa' }},
          {{ x: 0, y: -8, z: 0, r: 7.5, col: '#fed7aa' }},
          {{ x: dond, y: -23, z: 0, r: 17.5, col: '#fed7aa' }},
          {{ x: dond, y: -22, z: 17.5, r: 2.8, col: '#fdba74' }},
          {{ x: -17 + dond, y: -23, z: 0, r: 3.5, col: '#fed7aa' }},
          {{ x: 17 + dond, y: -23, z: 0, r: 3.5, col: '#fed7aa' }},
          {{ x: -6 + dond, y: -25, z: 15.5, r: 2.4, col: '#0f172a' }},
          {{ x: 6 + dond, y: -25, z: 15.5, r: 2.4, col: '#0f172a' }},
          {{ x: -3 + dond, y: -16, z: 16.5, r: 1.8, col: '#dc2626' }},
          {{ x: 0 + dond, y: -15.5, z: 17, r: 1.8, col: '#dc2626' }},
          {{ x: 3 + dond, y: -16, z: 16.5, r: 1.8, col: '#dc2626' }}
        ];

        if (isNatale) {{
          parti.push({{ x: dond, y: -37, z: 0, r: 16.5, col: '#ffffff' }});
          parti.push({{ x: 3 + dond, y: -49, z: -2, r: 11.5, col: '#dc2626' }});
          parti.push({{ x: 11 + dond, y: -59 + saluto * 0.2, z: -6, r: 5.5, col: '#ffffff' }});
        }} else {{
          parti.push({{ x: dond, y: -35, z: 0, r: 17.5, col: '#1e3a8a' }});
          parti.push({{ x: dond, y: -31, z: 7, r: 16, col: '#facc15' }});
        }}

        ctx.clearRect(0, 0, 164, 164);
        const cos = Math.cos(ang), sin = Math.sin(ang);
        const proiettate = parti.map(p => {{
          const rx = p.x * cos - p.z * sin;
          const rz = p.x * sin + p.z * cos;
          const sc = 230 / (230 - rz);
          return {{ sx: 82 + rx * sc, sy: 82 + (p.y + fy) * sc, sr: p.r * sc, z: rz, col: p.col }};
        }}).sort((a, b) => a.z - b.z);

        for (const s of proiettate) {{
          const g = ctx.createRadialGradient(s.sx - s.sr * 0.3, s.sy - s.sr * 0.3, s.sr * 0.1, s.sx, s.sy, s.sr);
          g.addColorStop(0, '#ffffff'); g.addColorStop(0.28, s.col); g.addColorStop(1, s.col);
          ctx.fillStyle = g;
          ctx.beginPath(); ctx.arc(s.sx, s.sy, Math.max(1, s.sr), 0, Math.PI * 2); ctx.fill();
        }}
        requestAnimationFrame(animate);
      }}
      requestAnimationFrame(animate);
    }})();
    </script>
    """
    st.components.v1.html(codice_html, height=0)
