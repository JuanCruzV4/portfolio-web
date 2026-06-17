import os
from flask import Flask, render_template, abort, session, redirect, url_for, send_from_directory, request
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Necesitamos una clave secreta para poder usar 'session' (guardar el idioma elegido)
app.secret_key = os.getenv('SECRET_KEY', 'mi_clave_secreta_para_desarrollo_local')

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL', 'sqlite:///portfolio.db'
).replace("postgres://", "postgresql://")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# MODELO DE LA BASE DE DATOS TRILINGÜE
class Proyecto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Campos en Español
    nombre_es = db.Column(db.String(100), nullable=False)
    descripcion_es = db.Column(db.Text, nullable=False)
    # Campos en Inglés
    nombre_en = db.Column(db.String(100), nullable=False)
    descripcion_en = db.Column(db.Text, nullable=False)
    
    tecnologias = db.Column(db.String(200), nullable=False) 
    link_repo = db.Column(db.String(200), nullable=True)
    link_deploy = db.Column(db.String(200), nullable=True)
    imagen_url = db.Column(db.Text, nullable=True)  # URL de Cloudinary

with app.app_context():
    db.create_all()

# DICCIONARIO DE TRADUCCIONES PARA TEXTOS FIJOS
TEXTOS = {
    'es': {
        'nav_quien': 'Quién Soy',
        'nav_hab': 'Habilidades',
        'nav_proy': 'Mis Proyectos',
        'hero_hola': 'Hola, soy',
        'hero_sub': 'Desarrollador de Software enfocado en soluciones robustas y escalables.',
        'hero_desc': 'Apasionado por la arquitectura limpia del backend utilizando Python y el diseño eficiente de bases de datos con PostgreSQL. Me encanta transformar ideas complejas en código limpio y aplicaciones listas para producción.',
        'hab_titulo': 'Mi Stack Tecnológico',
        'hab_sub': 'Las herramientas y tecnologías con las que construyo soluciones diariamente.',
        'proy_titulo': 'Proyectos Destacados',
        'proy_sub': 'Una ventana al software que he diseñado y construido.',
        'proy_vacio': 'La base de datos PostgreSQL está conectada con éxito, pero aún no tiene proyectos registrados.',
        'btn_ver': 'Explorar Proyecto →',
        'btn_volver': '← Volver al Portfolio',
        'stack_utilizado': 'Stack Utilizado',
        'sobre_proy': 'Descripción Técnica:',
        'btn_repo': 'Ver Código en GitHub',
        'btn_web': 'Visitar Sitio Web En Vivo',
        'btn_cv': 'Descargar CV',
        'tooltip_cv': 'Descargar CV en formato PDF',
        'filtro_todas': 'Todas las tecnologías',
    },
    'en': {
        'nav_quien': 'About Me',
        'nav_hab': 'Skills',
        'nav_proy': 'My Projects',
        'hero_hola': "Hi, I am",
        'hero_sub': 'Software Developer focused on robust and scalable solutions.',
        'hero_desc': 'Passionate about clean backend architecture using Python and efficient database design with PostgreSQL. I love transforming complex ideas into clean code and production-ready applications.',
        'hab_titulo': 'My Tech Stack',
        'hab_sub': 'The tools and technologies I use to build solutions on a daily basis.',
        'proy_titulo': 'Featured Projects',
        'proy_sub': 'A window into the software I have designed and built.',
        'proy_vacio': 'The PostgreSQL database is successfully connected, but has no registered projects yet.',
        'btn_ver': 'Explore Project →',
        'btn_volver': '← Back to Portfolio',
        'stack_utilizado': 'Tech Stack Used',
        'sobre_proy': 'Technical Description:',
        'btn_repo': 'View Code on GitHub',
        'btn_web': 'Visit Live Website',
        'btn_cv': 'Download Resume',
        'tooltip_cv': 'Download Resume in PDF format',
        'filtro_todas': 'All Technologies',
    }
}

@app.route('/')
def home():
    lang = session.get('lang', 'es')
    habilidades = ["Python", "Flask", "PostgreSQL", "Git & GitHub", "Bootstrap 5", "Data Science"]
    
    # 1. LEER EL PARÁMETRO DE LA URL
    tech_filter = request.args.get('tech')
    
    # 💡 DEBUG: Esto imprimirá en tu consola de VS Code qué tecnología estás filtrando
    print(f"Filtro activo: {tech_filter}") 
    
    # 2. PETICIÓN A LA BASE DE DATOS CON FILTRO CORREGIDO
    if tech_filter:
        # 💡 CORRECCIÓN: Usamos .contains() que es 100% compatible con SQLite y Postgres
        proyectos = Proyecto.query.filter(Proyecto.tecnologias.contains(tech_filter)).all()
    else:
        # Si no hay filtro, trae todos
        proyectos = Proyecto.query.all()
        
    # 3. OBTENER LISTA DE TECNOLOGÍAS ÚNICAS
    todas_techs = db.session.query(Proyecto.tecnologias).all()
    tech_set = set()
    for t in todas_techs:
        if t[0]:  # Verificamos que no sea nulo
            techs = [x.strip() for x in t[0].split(',')]
            tech_set.update(techs)
        
    lista_techs = sorted(list(tech_set))
    
    return render_template('index.html', 
                           t=TEXTOS[lang], 
                           lang=lang, 
                           habilidades=habilidades, 
                           proyectos=proyectos,
                           lista_techs=lista_techs,      
                           tech_filter=tech_filter)

@app.route('/proyecto/<int:proyecto_id>')
def ver_proyecto(proyecto_id):
    lang = session.get('lang', 'es')
    proyecto = Proyecto.query.get_or_404(proyecto_id)
    return render_template('proyecto.html', t=TEXTOS[lang], lang=lang, proyecto=proyecto)

# RUTA PARA CAMBIAR EL IDIOMA DINGÁMICAMENTE
@app.route('/set_language/<lang>')
def set_language(lang):
    if lang in ['es', 'en']:
        session['lang'] = lang
    return redirect(url_for('home'))  

@app.route('/descargar-cv')
def descargar_cv():
    lang = session.get('lang', 'es')

    carpeta_docs = os.path.join(app.root_path, 'static', 'docs')

    nombre_archivo = 'CV - Juan Cruz Vazquez.pdf'
    nombre_descarga = 'CV_Juan_Cruz_Vazquez_EN.pdf' if lang == 'en' else 'CV_Juan_Cruz_Vazquez_ES.pdf'

    ruta_archivo = os.path.join(carpeta_docs, nombre_archivo)
    if not os.path.exists(ruta_archivo):
        abort(404)

    try:
        return send_from_directory(
            carpeta_docs,
            nombre_archivo,
            as_attachment=True,
            download_name=nombre_descarga,
        )
    except FileNotFoundError:
        abort(404)



if __name__ == '__main__':
    app.run(debug=True)