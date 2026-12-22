// Configuración y funciones compartidas por index.html y adminthf.html

// ⚠️ Datos de Supabase (Project Settings → API). Mientras estén vacíos, el sistema
// funciona en MODO PRUEBA: usa datos/datos_prueba.js y guarda en este navegador.
const SUPABASE_URL = 'https://baieyuyzntqhxtytxlwi.supabase.co';
const SUPABASE_KEY = 'sb_publishable_EDOpgC9kFoQcc7RiSqPjDw_3ASZJnpq';
const TABLA = 'asistentes';

const MODO_PRUEBA = !SUPABASE_URL || !SUPABASE_KEY;
const db = MODO_PRUEBA ? null : window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY);

const $ = id => document.getElementById(id);
const unicos = arr => [...new Set(arr.map(v => (v ?? '').toString().trim()).filter(Boolean))];

// Para comparar nombres sin importar tildes, mayúsculas ni espacios de más
const normalizar = s => (s ?? '').toString().normalize('NFD').replace(/\p{M}/gu, '').toUpperCase().replace(/\s+/g, ' ').trim();

// Quita espacios, puntos y guiones de lo que se escribe
const limpiarDocumento = s => (s ?? '').toString().replace(/[\s.\-]/g, '').toUpperCase();

// Formas en que puede estar guardado un documento: los DNI tienen 8 dígitos y los
// carnés de extranjería 9, con ceros adelante (000123456) que la gente no suele escribir
function variantesDocumento(s) {
    const d = limpiarDocumento(s);
    if (!/^\d+$/.test(d)) return [d];
    const sinCeros = d.replace(/^0+/, '') || '0';
    return unicos([d, sinCeros, sinCeros.padStart(8, '0'), sinCeros.padStart(9, '0')]);
}

const formatoHora = (iso, conSegundos) => new Date(iso).toLocaleTimeString('es-PE', {
    hour: '2-digit', minute: '2-digit', ...(conSegundos ? { second: '2-digit' } : {}),
});

const edadTexto = e => (e === null || e === undefined || e === '') ? '' : (Number(e) === 1 ? '1 año' : Number(e) < 1 ? 'menos de 1 año' : e + ' años');

// Cada fila de la tabla es un HIJO, con los datos de su anfitrión repetidos.
// Un anfitrión = mismo documento + mismo nombre (si aún no tiene documento, solo el nombre).
// Sus filas (una por hijo) se juntan en una sola "familia".
function agruparFamilias(filas) {
    const mapa = new Map();
    filas.forEach(r => {
        const documento = (r.documento ?? '').toString().trim();
        const key = documento + '|' + normalizar(r.anfitrion);
        if (!mapa.has(key)) mapa.set(key, { key, documento, anfitrion: (r.anfitrion ?? '').trim(), filas: [] });
        mapa.get(key).filas.push(r);
    });
    return [...mapa.values()].map(f => {
        const horas = f.filas.filter(r => r.registrado && r.hora_ingreso).map(r => r.hora_ingreso).sort();
        const hijos = f.filas
            .filter(r => (r.hijo_nombre ?? '').trim())
            .map(r => ({ id: r.id, nombre: r.hijo_nombre.trim(), edad: r.hijo_edad, registrado: !!r.registrado, hora: r.hora_ingreso }))
            .sort((a, b) => (Number(b.edad) || 0) - (Number(a.edad) || 0));
        return {
            ...f,
            ids: f.filas.map(r => r.id),
            hijos,
            sedes: unicos(f.filas.map(r => r.sede)),
            puestos: unicos(f.filas.map(r => r.puesto)),
            segmentos: unicos(f.filas.map(r => r.segmento)),
            codigos: unicos(f.filas.map(r => r.codigo_personal)),
            franquicias: unicos(f.filas.map(r => r.segmento).filter(s => /^FQC /.test(s ?? '')).map(s => 'FRANQUICIA ' + s.slice(4))),
            registrado: f.filas.some(r => r.registrado),
            completo: f.filas.every(r => r.registrado),
            hora: horas[0] || null,
            manual: f.filas.some(r => r.registro_manual),
            autoregistro: f.filas.some(r => r.solicitud === 'aprobada'),
            pendiente: f.filas.some(r => r.solicitud === 'pendiente'),
        };
    }).map(f => {
        // En FFUU se muestra el puesto; en franquicias, el nombre de la franquicia
        const esFranquicia = !f.puestos.length && f.franquicias.length > 0;
        return { ...f, etiquetaTipo: esFranquicia ? 'Franquicia' : 'Puesto', etiqueta: (esFranquicia ? f.franquicias : f.puestos).join(' / ') };
    });
}

// ======================================================================
// Acceso a datos. Misma interfaz en Supabase y en modo prueba.
// ======================================================================
const COLUMNAS = 'id, codigo_personal, anfitrion, documento, puesto, sede, segmento, hijo_nombre, hijo_edad, registrado, hora_ingreso, registro_manual, solicitud';

// ----- Modo prueba: los datos viven en el navegador (localStorage) -----
const CLAVE_PRUEBA = 'felicidad_prueba_v3';
function leerPrueba() {
    const guardado = localStorage.getItem(CLAVE_PRUEBA);
    if (guardado) return JSON.parse(guardado);
    const base = (window.DATOS_PRUEBA || []).map(r => ({ ...r, registrado: false, hora_ingreso: null, registro_manual: false, solicitud: null }));
    localStorage.setItem(CLAVE_PRUEBA, JSON.stringify(base));
    return base;
}
const guardarPrueba = filas => localStorage.setItem(CLAVE_PRUEBA, JSON.stringify(filas));
const esperar = () => new Promise(r => setTimeout(r, 250));   // simula la demora de internet
function reiniciarPrueba() { localStorage.removeItem(CLAVE_PRUEBA); location.reload(); }

// Las filas de solicitudes pendientes o rechazadas no forman parte de la lista
const enLista = r => !r.solicitud || r.solicitud === 'aprobada';

// Filas cuyo documento coincide con lo escrito (sin las solicitudes rechazadas)
async function buscarPorDocumento(texto) {
    const variantes = variantesDocumento(texto);
    if (MODO_PRUEBA) { await esperar(); return leerPrueba().filter(r => r.documento && variantes.includes(r.documento) && r.solicitud !== 'rechazada'); }
    const { data, error } = await db.from(TABLA).select(COLUMNAS).in('documento', variantes);
    if (error) throw error;
    return data.filter(r => r.solicitud !== 'rechazada');
}

// Todas las filas. Supabase devuelve máximo 1000 por consulta, así que se pide por páginas
async function traerTodas() {
    if (MODO_PRUEBA) return leerPrueba();
    let todas = [];
    for (let desde = 0; ; desde += 1000) {
        const { data, error } = await db.from(TABLA).select(COLUMNAS).order('id').range(desde, desde + 999);
        if (error) throw error;
        todas = todas.concat(data);
        if (data.length < 1000) return todas;
    }
}

// Marca el ingreso de las filas indicadas (los hijos que vinieron).
// El filtro registrado=false evita pisar la hora si ya se registró desde otro equipo.
// Devuelve la hora guardada en la base (confirmación de que quedó escrito),
// o null si ya estaban registradas. Si algo falla, lanza un error.
async function marcarIngreso(ids) {
    if (MODO_PRUEBA) {
        await esperar();
        const filas = leerPrueba();
        const hora = new Date().toISOString();
        const cambiadas = filas.filter(r => ids.includes(r.id) && !r.registrado && enLista(r));
        cambiadas.forEach(r => { r.registrado = true; r.hora_ingreso = hora; });
        guardarPrueba(filas);
        return cambiadas.length ? hora : null;
    }
    const { data, error } = await db
        .from(TABLA)
        .update({ registrado: true, hora_ingreso: new Date().toISOString() })
        .in('id', ids)
        .eq('registrado', false)
        .or('solicitud.is.null,solicitud.eq.aprobada')
        .select('id, hora_ingreso');
    if (error) throw error;
    return data.length ? data[0].hora_ingreso : null;
}

// ----- Agregar manualmente desde la página pública -----
// Queda como SOLICITUD PENDIENTE: no da acceso hasta que el staff la valide.
async function enviarSolicitud(filas) {
    const nuevas = filas.map(f => ({ ...f, registrado: false, hora_ingreso: new Date().toISOString(), registro_manual: true, solicitud: 'pendiente' }));
    if (MODO_PRUEBA) {
        await esperar();
        const todas = leerPrueba();
        let id = Math.max(0, ...todas.map(r => r.id));
        nuevas.forEach(r => todas.push({ id: ++id, ...r }));
        guardarPrueba(todas);
        return;
    }
    const { error } = await db.from(TABLA).insert(nuevas);
    if (error) throw error;
}

// El staff aprueba (da el ingreso, con la hora de la aprobación) o rechaza una solicitud
async function resolverSolicitud(ids, aprobar) {
    const cambios = aprobar
        ? { solicitud: 'aprobada', registrado: true, hora_ingreso: new Date().toISOString() }
        : { solicitud: 'rechazada' };
    if (MODO_PRUEBA) {
        await esperar();
        const filas = leerPrueba();
        const c = filas.filter(r => ids.includes(r.id) && r.solicitud === 'pendiente');
        c.forEach(r => Object.assign(r, cambios));
        guardarPrueba(filas);
        return c.length > 0;
    }
    const { data, error } = await db.from(TABLA).update(cambios).in('id', ids).eq('solicitud', 'pendiente').select('id');
    if (error) throw error;
    return data.length > 0;
}

// Filas actuales de una familia, leídas de nuevo desde la base
async function releerFamilia(familia) {
    if (MODO_PRUEBA) { const ids = familia.ids; return agruparFamilias(leerPrueba().filter(r => ids.includes(r.id)))[0]; }
    const { data, error } = await db.from(TABLA).select(COLUMNAS).in('id', familia.ids);
    if (error) throw error;
    return agruparFamilias(data)[0];
}

// Registro de emergencia: una fila por hijo (o una sola si no se anotaron hijos)
async function insertarEmergencia(filas) {
    const hora = new Date().toISOString();
    const nuevas = filas.map(f => ({ ...f, registrado: true, hora_ingreso: hora, registro_manual: true }));
    if (MODO_PRUEBA) {
        await esperar();
        const todas = leerPrueba();
        let id = Math.max(0, ...todas.map(r => r.id));
        nuevas.forEach(r => todas.push({ id: ++id, ...r }));
        guardarPrueba(todas);
        return;
    }
    const { error } = await db.from(TABLA).insert(nuevas);
    if (error) throw error;
}

function crearChips(contenedor, textos) {
    contenedor.replaceChildren(...textos.map(t => {
        const chip = document.createElement('span');
        chip.className = 'chip';
        chip.textContent = t;
        return chip;
    }));
}

// Aviso visible cuando se está en modo prueba
if (MODO_PRUEBA) document.addEventListener('DOMContentLoaded', () => {
    const b = document.createElement('div');
    b.className = 'banner-prueba';
    b.innerHTML = 'MODO PRUEBA · los registros se guardan solo en este navegador · <button type="button">Reiniciar datos</button>';
    b.querySelector('button').onclick = () => { if (confirm('¿Borrar todos los registros de prueba?')) reiniciarPrueba(); };
    document.body.prepend(b);
    if (!window.DATOS_PRUEBA) b.insertAdjacentText('beforeend', ' · ⚠️ falta datos/datos_prueba.js');
});
