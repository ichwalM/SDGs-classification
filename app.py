from flask import Flask, render_template, request
import google.generativeai as genai
import json
import os

from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

class PrefixMiddleware(object):
    def __init__(self, app, prefix=''):
        self.app = app
        self.prefix = prefix

    def __call__(self, environ, start_response):
        if environ['PATH_INFO'].startswith(self.prefix):
            environ['PATH_INFO'] = environ['PATH_INFO'][len(self.prefix):]
            environ['SCRIPT_NAME'] = self.prefix
            return self.app(environ, start_response)
        else:
            start_response('404', [('Content-Type', 'text/plain')])
            return ["URL tidak ditemukan. Pastikan akses via /sdgs-clasiffication".encode()]

app.wsgi_app = PrefixMiddleware(app.wsgi_app, prefix='/sdgs-clasiffication')

API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("API Key tidak ditemukan! Pastikan file .env sudah dibuat.")

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel(model_name="gemini-2.0-flash")

@app.route('/', methods=['GET', 'POST'])
def index():
    prediction_results = []
    text_input = ""
    
    if request.method == 'POST':
        text_input = request.form['article_text']
        
        if text_input:
            try:
                
                prompt = f"""
                Kamu adalah pakar klasifikasi SDG PBB. Analisis teks berikut dan tentukan 3 SDG paling relevan.
                
                Teks: "{text_input}"

                Berikan output HANYA dalam format JSON Array valid.
                Setiap item harus memiliki field berikut:
                - sdg_no: (Angka SDG)
                - title_id: (Nama Resmi SDG dalam Bahasa Indonesia)
                - title_en: (Nama Resmi SDG dalam Bahasa Inggris)
                - reason_id: (Alasan relevansi dalam Bahasa Indonesia)
                - reason_en: (Alasan relevansi dalam Bahasa Inggris)
                - score: (Persentase keyakinan)

                Contoh Format Output:
                [
                    {{
                        "sdg_no": 4, 
                        "title_id": "Pendidikan Berkualitas",
                        "title_en": "Quality Education",
                        "reason_id": "Artikel membahas kurikulum baru.",
                        "reason_en": "The article discusses new curriculum.",
                        "score": "95%"
                    }}
                ]
                """
                
                response = model.generate_content(prompt)
                raw_text = response.text
                
                
                start_index = raw_text.find('[')
                end_index = raw_text.rfind(']') + 1
                
                if start_index != -1 and end_index != -1:
                    clean_json = raw_text[start_index:end_index]
                    prediction_results = json.loads(clean_json)
                else:
                    prediction_results = [{"sdg_no": "?", "title_id": "Error", "reason_id": "JSON tidak ditemukan."}]

            except Exception as e:
                print(f"Error: {e}")
                prediction_results = [{"sdg_no": "Err", "title_id": "Gagal", "reason_id": str(e)}]

    return render_template('index.html', results=prediction_results, original_text=text_input)

if __name__ == '__main__':
    app.run(debug=True, port=5000)