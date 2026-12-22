import zipfile, re, sys, xml.etree.ElementTree as ET
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def col2n(c):
    n=0
    for ch in c: n=n*26+ord(ch)-64
    return n-1
def leer(path):
    z=zipfile.ZipFile(path)
    ss=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS):
            ss.append(''.join(t.text or '' for t in si.iter('{%s}t'%NS['m'])))
    wb=ET.fromstring(z.read('xl/workbook.xml'))
    rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    rmap={r.get('Id'):r.get('Target') for r in rels}
    hojas={}
    for s in wb.find('m:sheets',NS):
        rid=s.get('{%s}id'%NS['r']); t=rmap[rid]; t=t.lstrip('/'); 
        if not t.startswith('xl/'): t='xl/'+t
        hojas[s.get('name')]=t
    return z,ss,hojas
def filas(z,ss,target):
    root=ET.fromstring(z.read(target))
    out=[]
    for row in root.iter('{%s}row'%NS['m']):
        vals={}
        for c in row.findall('m:c',NS):
            ref=c.get('r'); col=col2n(re.match(r'[A-Z]+',ref).group())
            t=c.get('t'); v=c.find('m:v',NS)
            if t=='s' and v is not None: val=ss[int(v.text)]
            elif t=='inlineStr': val=''.join(x.text or '' for x in c.iter('{%s}t'%NS['m']))
            else: val=v.text if v is not None else ''
            vals[col]=val
        if vals:
            m=max(vals); out.append([vals.get(i,'') for i in range(m+1)])
        else: out.append([])
    return out
if __name__=='__main__':
    z,ss,h=leer(sys.argv[1])
    for name,t in h.items():
        f=filas(z,ss,t)
        print('====',repr(name),len(f),'filas')
        for r in f[:6]: print('  ',r[:25])
