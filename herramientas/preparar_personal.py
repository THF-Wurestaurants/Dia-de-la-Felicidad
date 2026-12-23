# Personal activo del reporte histórico (sin provincia) -> SQL de carga y datos de prueba
# Uso: py -3 -I preparar_personal.py <reporte_historico> <carpeta_salida>
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leer_xlsx import leer, filas
PROVINCIA = {'PARDOS CHICLAYO', 'PARDOS PIURA OP'}
lim = lambda s: re.sub(r'\s+', ' ', (s or '').strip()).upper()
def num(s):
    try: return str(int(float(s)))
    except ValueError: return (s or '').strip()
reporte, salida = sys.argv[1:3]
z, ss, h = leer(reporte); P = {}
for r in filas(z, ss, list(h.values())[0])[1:]:
    r = r + [''] * 17
    if r[4].strip() != 'Activo' or lim(r[2]) in PROVINCIA: continue
    doc = lim(r[7]) or lim(r[15]) or lim(r[16])
    if not doc: continue
    P[doc] = dict(documento=doc, codigo_personal=num(r[5]), nombres=lim(r[6]), puesto=lim(r[8]), sede=lim(r[2]))
P = list(P.values())
q = lambda x: "'" + x.replace("'", "''") + "'"
with open(os.path.join(salida, 'carga_personal.sql'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('-- Personal activo de Lima (%d personas). Ejecutar después de supabase.sql. Se puede repetir.\n' % len(P))
    f.write('insert into public.personal (documento, codigo_personal, nombres, puesto, sede) values\n')
    f.write(',\n'.join('(%s, %s, %s, %s, %s)' % tuple(q(p[k]) for k in ('documento', 'codigo_personal', 'nombres', 'puesto', 'sede')) for p in P))
    f.write('\non conflict (documento) do update set codigo_personal = excluded.codigo_personal, nombres = excluded.nombres,\n')
    f.write('    puesto = excluded.puesto, sede = excluded.sede;\n\nselect count(*) as personal from public.personal;\n')
with open(os.path.join(salida, 'personal_prueba.js'), 'w', encoding='utf-8') as f:
    f.write('// Datos reales SOLO para pruebas locales. Nunca subir.\nwindow.PERSONAL_PRUEBA = ')
    json.dump(P, f, ensure_ascii=False); f.write(';\n')
print('personal:', len(P), '| con cero inicial:', sum(1 for p in P if p['documento'].startswith('0')))
