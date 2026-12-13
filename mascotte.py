import streamlit as st
from datetime import date

def mostra_mascotte_assistente(sezione, ruolo_utente):
    oggi = date.today()
    is_natale = (oggi.month == 12 and oggi.day >= 8) or (oggi.month == 1 and oggi.day <= 6)
    natale_js = "true" if is_natale else "false"

    suggerimenti = {
        "Anagrafica Volontari": "Sei nell'Anagrafica! Cliccami se hai dubbi su come registrare un collega o caricare patenti e corsi.",
        "Mezzi e Attrezzature": "Sezione Mezzi! Cliccami se non sai come aggiornare i km, filtrare per POS o segnalare un guasto.",
        "Missioni": "Area Missioni! Cliccami se sei indeciso tra Missione Istantanea e Programmata.",
        "Calendario Eventi": "Calendario! Cliccami per sapere come confermare la tua presenza agli eventi.",
        "Grafici e Report": "Report Admin! Cliccami per sapere come scaricare il foglio presenze in Excel."
    }
    msg = suggerimenti.get(sezione, "Ciao! Cliccami se hai bisogno di aiuto!").replace('"', '\\"')

    codice_html = f"""
    <script>
    (function() {{
      const doc = window.parent.document;
      const isNatale = {natale_js};
      const msgPagina = "{msg}";

      const oldBox = doc.getElementById('pc-mascotte-3d-wrapper');
      if (oldBox) oldBox.remove();

      const wrapper = doc.createElement('div');
      wrapper.id = 'pc-mascotte-3d-wrapper';
      wrapper.style.cssText = 'position:fixed; bottom:18px; right:18px; z-index:999999; display:flex; flex-direction:column; align-items:flex-end; font-family:sans-serif; pointer-events:none;';

      const bubble = doc.createElement('div');
      bubble.style.cssText = 'background:white; color:#0f172a; border:2px solid #1e3a8a; border-left:6px solid #facc15; border-radius:14px; padding:12px 14px; width:260px; max-width:80vw; box-shadow:0 10px 25px rgba(0,0,0,0.2); margin-bottom:8px; pointer-events:auto; display:none; font-size:0.85rem; line-height:1.35;';

      bubble.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <strong style="color:#1e3a8a;">🛡️ Guida Protezione Civile</strong>
          <button id="pc-close-btn" style="background:none; border:none; font-weight:bold; cursor:pointer; color:#64748b; font-size:1rem;">✕</button>
        </div>
        <div id="pc-msg-box" style="margin-bottom:10px; color:#334155;">${{msgPagina}}</div>
        <div style="display:flex; flex-direction:column; gap:5px;">
          <button class="pc-q" data-a="Solo Admin: vai su Anagrafica Volontari -> Registra Nuovo Volontario, inserisci Nome Utente e Password." style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a;">👤 Come aggiungo un volontario?</button>
          <button class="pc-q" data-a="Istantanea = Emergenza (Capisquadra/Admin). Programmata = Servizio pianificato con POS/Autisti (solo Admin)." style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a;">🚨 Istantanea vs Programmata?</button>
          <button class="pc-q" data-a="Vai su Mezzi e Attrezzature: in fondo trovi i riquadri per aggiornare i km o segnalare un guasto." style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a;">🚒 Come aggiorno km o guasti?</button>
          <button class="pc-q" data-a="Apri Calendario Eventi e clicca su Ci sono o Assente sotto l'evento del mese." style="text-align:left; background:#eff6ff; border:1px solid #bfdbfe; padding:6px; border-radius:6px; cursor:pointer; font-size:0.78rem; color:#1e3a8a;">📅 Come confermo la presenza?</button>
        </div>
      `;

      const canvas = doc.createElement('canvas');
      canvas.width = 160;
      canvas.height = 160;
      canvas.style.cssText = 'width:80px; height:80px; cursor:pointer; pointer-events:auto; filter:drop-shadow(0 6px 10px rgba(15,23,42,0.35)); touch-action:none;';

      wrapper.appendChild(bubble);
      wrapper.appendChild(canvas);
      doc.body.appendChild(wrapper);

      bubble.querySelector('#pc-close-btn').onclick = () => {{ bubble.style.display = 'none'; }};
      bubble.querySelectorAll('.pc-q').forEach(b => {{
        b.onclick = () => {{ bubble.querySelector('#pc-msg-box').innerText = b.getAttribute('data-a'); }};
      }});

      let isDragging = false, hasMoved = false, startX, startY, origR, origB, spinExtra = 0;

      canvas.addEventListener('pointerdown', (e) => {{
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
          {{ x: -12, y: 50, z: 4, r: 8.5, col: '#1e293b' }},
          {{ x: 12, y: 50, z: 4, r: 8.5, col: '#1e293b' }},
          {{ x: 0, y: 31, z: 0, r: 28, col: '#facc15' }},
          {{ x: 0, y: 12, z: 0, r: 24, col: '#facc15' }},
          {{ x: -12, y: 20, z: 17, r: 8, col: '#1e3a8a' }},
          {{ x: 12, y: 20, z: 17, r: 8, col: '#1e3a8a' }},
          {{ x: -12, y: 20, z: -17, r: 8, col: '#1e3a8a' }},
          {{ x: 12, y: 20, z: -17, r: 8, col: '#1e3a8a' }},
          {{ x: -31, y: 16, z: 0, r: 9, col: '#facc15' }},
          {{ x: -35, y: 29, z: 4, r: 7, col: '#fed7aa' }},
          {{ x: 31, y: 6, z: 4, r: 9, col: '#facc15' }},
          {{ x: 40, y: -9 + saluto, z: 10, r: 7.5, col: '#fed7aa' }},
          {{ x: dond, y: -21, z: 0, r: 24, col: '#fed7aa' }},
          {{ x: -8 + dond, y: -23, z: 21, r: 3.3, col: '#0f172a' }},
          {{ x: 8 + dond, y: -23, z: 21, r: 3.3, col: '#0f172a' }},
          {{ x: 0 + dond, y: -12, z: 23, r: 3, col: '#dc2626' }}
        ];
        if (isNatale) {{
          parti.push({{ x: dond, y: -40, z: 0, r: 21, col: '#ffffff' }});
          parti.push({{ x: 4 + dond, y: -55, z: -3, r: 14, col: '#dc2626' }});
          parti.push({{ x: 14 + dond, y: -67 + saluto * 0.2, z: -7, r: 7, col: '#ffffff' }});
        }} else {{
          parti.push({{ x: dond, y: -37, z: 0, r: 23, col: '#1e3a8a' }});
          parti.push({{ x: dond, y: -32, z: 7, r: 21, col: '#facc15' }});
        }}

        ctx.clearRect(0, 0, 160, 160);
        const cos = Math.cos(ang), sin = Math.sin(ang);
        const proiettate = parti.map(p => {{
          const rx = p.x * cos - p.z * sin;
          const rz = p.x * sin + p.z * cos;
          const sc = 220 / (220 - rz);
          return {{ sx: 80 + rx * sc, sy: 88 + (p.y + fy) * sc, sr: p.r * sc, z: rz, col: p.col }};
        }}).sort((a, b) => a.z - b.z);

        for (const s of proiettate) {{
          const g = ctx.createRadialGradient(s.sx - s.sr * 0.3, s.sy - s.sr * 0.3, s.sr * 0.1, s.sx, s.sy, s.sr);
          g.addColorStop(0, '#ffffff'); g.addColorStop(0.3, s.col); g.addColorStop(1, s.col);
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
