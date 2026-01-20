import os
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from docx import Document
from pptx import Presentation
import qrcode
import io
import base64
import socket

app = Flask(__name__)
app.secret_key = 'chiave_segretissima_sondaggi_live'
ADMIN_PASSWORD = "Collage2026"

def parse_docx(file):
    doc = Document(file)
    questions = []
    current_q = None
    
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text: continue
        
        if text.endswith('?'):
            if current_q: questions.append(current_q)
            current_q = {"question": text, "options": []}
        elif current_q and (para.style.name.startswith('List') or text.startswith(('-', '*', '•')) or (len(text) > 2 and text[1] in ('.', ')'))):
            # Pulizia prefissi (A., 1., -, •)
            clean_text = text
            if text[0] in ('-', '*', '•'): clean_text = text[1:].strip()
            elif text[1] in ('.', ')'): clean_text = text[2:].strip()
            current_q["options"].append(clean_text)
            
    if current_q: questions.append(current_q)
    return questions

def parse_pptx(file):
    prs = Presentation(file)
    questions = []
    
    for slide in prs.slides:
        q_text = ""
        options = []
        for shape in slide.shapes:
            if not shape.has_text_frame: continue
            for paragraph in shape.text_frame.paragraphs:
                text = paragraph.text.strip()
                if not text: continue
                
                if text.endswith('?') and not q_text:
                    q_text = text
                elif q_text:
                    options.append(text)
        
        if q_text and options:
            questions.append({"question": q_text, "options": options})
            
    return questions

@app.route('/import', methods=['POST'])
def import_file():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    
    if 'file' not in request.files: return jsonify({"error": "Nessun file inviato"}), 400
    file = request.files['file']
    filename = file.filename.lower()
    
    try:
        if filename.endswith('.docx'):
            data = parse_docx(file)
        elif filename.endswith('.pptx'):
            data = parse_pptx(file)
        else:
            return jsonify({"error": "Formato non supportato (solo .docx o .pptx)"}), 400
            
        return jsonify({"questions": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/upload_bg', methods=['POST'])
def upload_bg():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    
    if 'file' not in request.files: return jsonify({"error": "Nessun file inviato"}), 400
    file = request.files['file']
    if file.filename == '': return jsonify({"error": "Nessun file selezionato"}), 400
    
    try:
        folder = os.path.join(app.root_path, 'static', 'uploads')
        os.makedirs(folder, exist_ok=True)
        
        import time
        ext = os.path.splitext(file.filename)[1]
        filename = f"bg_{int(time.time())}{ext}"
        path = os.path.join(folder, filename)
        file.save(path)
        
        return jsonify({"url": url_for('static', filename=f'uploads/{filename}')})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def get_lan_ip():
    """Trova l'IP locale per il QR Code."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 1))
        IP = s.getsockname()[0]
    except:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def generate_qr(data):
    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()

@app.route('/', methods=['GET', 'POST'])
def login():
    # Se già loggato, vai alla dashboard
    if session.get('logged_in'):
        return redirect(url_for('admin_dashboard'))
    
    error = None
    if request.method == 'POST':
        if request.form['password'] == ADMIN_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            error = "Password Errata"
            
    return render_template('login.html', error=error)

@app.route('/admin')
def admin_dashboard():
    # Protezione pagina
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    # Usa l'host della richiesta corrente per il QR Code (funziona sia in locale che online)
    host = request.host_url.rstrip('/')
    vote_url = f"{host}/vote"
    qr = generate_qr(vote_url)
    return render_template('admin.html', qr=qr, url=vote_url)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/vote')
def vote():
    return render_template('vote.html')

@app.route('/projector')
def projector():
    host = request.host_url.rstrip('/')
    vote_url = f"{host}/vote"
    qr = generate_qr(vote_url)
    return render_template('projector.html', qr=qr, url=vote_url)

if __name__ == '__main__':
    print(f"--- COLLAGE SURVEY SMART AVVIATO ---")
    # Usa la porta fornita dall'ambiente (necessario per Render/Heroku)
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)