# Prepara los datos del Día de la Felicidad (una fila por hijo)
# Uso: py -3 -I preparar.py <excel_felicidad> <reporte_historico> <carpeta_franquicias> <carpeta_salida>
import sys, collections, re, csv, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leer_xlsx import leer, filas
from cruce_fqc import leer_fqc, emparejar
lim = lambda s: re.sub(r'\s+', ' ', (s or '').strip()).upper()
def num(s):
    s = (s or '').strip()
    try: return str(int(float(s)))
    except ValueError: return s

def edad(s):
    # Algunas edades vienen como texto ("1 AÑO 4 MESES"): se toma el número de años
    v = num(s)
    if v.isdigit(): return v
    t = (s or '').upper()
    m = re.match(r'\s*(\d+)\s*A', t)          # "1 AÑO 4 MESES" -> 1
    if m: return m.group(1)
    return '0' if 'MES' in t else ''          # "8 MESES" -> 0 años

excel, reporte, carpeta_fqc, salida = sys.argv[1:5]
z, ss, h = leer(excel)
L = [r + [''] * 13 for r in filas(z, ss, h['Data LIMA filtrada'])[1:]]
L = [r for r in L if any(x.strip() for x in r[:12])]

# Reporte histórico: código -> nombre, documento, puesto (solo activos)
z2, ss2, h2 = leer(reporte); rep = {}
for r in filas(z2, ss2, list(h2.values())[0])[1:]:
    r = r + [''] * 17
    if r[4].strip() != 'Activo': continue
    d = num(r[7]) or lim(r[15]) or lim(r[16])
    rep[num(r[5])] = dict(nombre=lim(r[6]), doc=d, puesto=lim(r[8]))

F = leer_fqc(carpeta_fqc)
out = []; motivos = collections.Counter(); sin_doc = []
for r in L:
    cod = num(r[0]); seg = lim(r[1]); ffuu = seg == 'FFUU'
    anf = lim(r[2].replace(',', ' ')); hijo = lim(r[5] + ' ' + r[6]) if ffuu else lim(r[5])
    doc, puesto = '', ''
    if ffuu:
        info = rep.get(cod)
        if info: anf, doc, puesto = info['nombre'], info['doc'], info['puesto']; motivos['FFUU por código'] += 1
        else: motivos['FFUU sin código en reporte'] += 1
    else:
        d, _, m = emparejar(anf, hijo, F)
        if d: doc = d; motivos['FQC por nombre'] += 1
        else: motivos['FQC ' + m.split()[0]] += 1
    if doc.isdigit() and len(doc) < 8: doc = doc.zfill(8)   # DNI con ceros adelante
    if not doc: sin_doc.append((seg, anf, hijo, lim(r[8])))
    out.append(dict(codigo_personal=cod, anfitrion=anf, documento=doc, puesto=puesto,
        sede=lim(r[8]), segmento=seg.replace('FRANQUICIA ', 'FQC '), hijo_nombre=hijo, hijo_edad=edad(r[10]),
        hijo_rango=re.sub(r'^0(?=\d)', '', re.sub(r'\s+', ' ', r[11].strip())), hijo_genero=lim(r[4])))

# Filas agregadas después (ya procesadas y cargadas aparte): se suman para que el archivo quede completo
extra = os.path.join(salida, 'adicionales_procesados.csv')
if os.path.exists(extra):
    out += list(csv.DictReader(open(extra, encoding='utf-8')))

os.makedirs(salida, exist_ok=True)
with open(os.path.join(salida, 'asistentes.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
with open(os.path.join(salida, 'datos_prueba.js'), 'w', encoding='utf-8') as f:
    f.write('// Datos reales SOLO para pruebas locales. Nunca subir (datos/ está en .gitignore)\nwindow.DATOS_PRUEBA = ')
    json.dump([dict(id=i + 1, **o) for i, o in enumerate(out)], f, ensure_ascii=False); f.write(';\n')

fam = {}
for o in out: fam.setdefault((o['documento'], o['anfitrion']), o)
sin = {(o['anfitrion'], o['sede'], o['segmento']) for o in out if not o['documento']}
print('hijos:', len(out), '| anfitriones:', len(fam), '| anfitriones sin documento:', len(sin))
print('cruces por fila:', dict(motivos))
d = collections.defaultdict(set)
for o in out:
    if o['documento']: d[o['documento']].add(o['anfitrion'])
print('mismo documento con nombres distintos:', {k: v for k, v in d.items() if len(v) > 1})
print('DNI corregidos en archivos de franquicia (revisar):')
for a, v in leer_fqc.revisar.items(): print('   ', a, sorted(v))
print('anfitriones sin documento:')
for x in sorted(sin, key=lambda t: (t[2], t[0])): print('   ', x[2], '|', x[0], '|', x[1])
