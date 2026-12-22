# Lee los registros de franquicias -> lista de (anfitrion, puesto, dni, restaurante, franquicia, hijo, edad)
import sys, glob, os, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leer_xlsx import leer, filas
def norm(s):
    s = unicodedata.normalize('NFD', (s or '')).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Za-z ]', ' ', s)).strip().upper()
def doc(s):
    s = (s or '').strip()
    if not s: return ''
    try:
        v = str(int(float(s)))
        return v.zfill(8) if len(v) <= 8 else v
    except ValueError:
        return re.sub(r'[\s.\-]', '', s).upper()
def leer_fqc(carpeta):
    out = []
    for f in sorted(glob.glob(os.path.join(carpeta, 'Data FQC*.xlsx'))):
        fq = re.search(r'FQC ([A-Z]+)', os.path.basename(f)).group(1)
        z, ss, h = leer(f)
        for name, t in h.items():
            if name.startswith('Distrib'): continue
            for r in filas(z, ss, t):
                r = r + [''] * 11
                if not r[0].strip() or r[0].startswith(('D', 'Completar', 'Apellidos')) and ('REGISTRO' in r[0].upper() or 'Completar' in r[0] or 'anfitri' in r[0]):
                    continue
                if not r[5].strip(): continue
                out.append(dict(anfitrion=norm(r[0]), puesto=re.sub(r'\s+', ' ', r[1]).strip().upper(), dni=doc(r[2]),
                                rest=norm(r[3]), fqc=fq, hijo=norm(r[5]), edad=r[8]))
    # Un mismo anfitrión con DNI distintos (casi siempre por arrastrar la celda en Excel: 12345678, 12345679...):
    # se usa el primero que aparece y se anota para revisar
    primero, revisar = {}, {}
    for x in out:
        if x['dni']: primero.setdefault(x['anfitrion'], x['dni'])
    for x in out:
        p = primero.get(x['anfitrion'])
        if p and x['dni'] and x['dni'] != p:
            revisar.setdefault(x['anfitrion'], {p}).add(x['dni']); x['dni'] = p
    leer_fqc.revisar = revisar
    return out

def toks(s): return set(w for w in norm(s).split() if len(w) > 1)

def emparejar(anfitrion, hijo, F):
    """Devuelve (dni, puesto, motivo) del registro de franquicia que mejor coincide, o (None, None, motivo)."""
    ta, th = toks(anfitrion), toks(hijo)
    puntajes = []
    for x in F:
        if not x['dni']: continue
        ch, ca = len(th & toks(x['hijo'])), len(ta & toks(x['anfitrion']))
        exacto = th == toks(x['hijo'])
        if (exacto or ch >= 2) and ca >= 1:
            puntajes.append((exacto, ch, ca, x))
    if not puntajes:
        # sin hijo: el anfitrión debe coincidir casi completo
        for x in F:
            if x['dni'] and len(ta) >= 2 and ta <= toks(x['anfitrion']):
                puntajes.append((False, 0, len(ta), x))
    if not puntajes: return None, None, 'sin cruce'
    puntajes.sort(key=lambda p: (p[0], p[1], p[2]), reverse=True)
    mejor = puntajes[0][:3]
    dnis = {p[3]['dni'] for p in puntajes if p[:3] == mejor}
    if len(dnis) > 1: return None, None, 'ambiguo ' + ','.join(sorted(dnis))
    return puntajes[0][3]['dni'], puntajes[0][3]['puesto'], 'ok'
