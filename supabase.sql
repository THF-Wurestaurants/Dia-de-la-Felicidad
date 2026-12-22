-- Día de la Felicidad · tabla de asistentes y permisos
-- Una fila por HIJO, con los datos de su anfitrión repetidos.
-- Supabase → SQL Editor → New query → pegar todo → Run. Se puede volver a ejecutar sin problema.

create table if not exists public.asistentes (
    id               bigint generated always as identity primary key,
    codigo_personal  text,                      -- vacío en franquicias
    anfitrion        text not null,
    documento        text,                      -- TEXT para no perder ceros; vacío si aún no se tiene
    puesto           text,
    sede             text,
    segmento         text,                      -- FFUU, FQC SILVA, FQC URSUS, ..., EMERGENCIA, AGREGADO MANUAL
    hijo_nombre      text,
    hijo_edad        smallint,
    hijo_rango       text,
    hijo_genero      text,
    registrado       boolean not null default false,
    hora_ingreso     timestamptz,
    registro_manual  boolean not null default false,
    solicitud        text check (solicitud in ('pendiente', 'aprobada', 'rechazada'))
                     -- null = de la lista o emergencia; 'pendiente' = agregado desde el celular, falta validar
);

create index if not exists asistentes_documento_idx on public.asistentes (documento);

alter table public.asistentes enable row level security;
grant select, insert, update on public.asistentes to anon;

-- Lectura y marcado de ingreso desde la página pública y el panel (clave publishable = rol anon)
drop policy if exists "anon puede leer" on public.asistentes;
create policy "anon puede leer" on public.asistentes
    for select to anon using (true);

drop policy if exists "anon puede marcar ingreso" on public.asistentes;
create policy "anon puede marcar ingreso" on public.asistentes
    for update to anon using (true) with check (registrado = true or solicitud = 'rechazada');

-- Solo se pueden agregar: emergencias del staff (ya registradas) o solicitudes pendientes desde el celular
drop policy if exists "anon solo inserta emergencias o solicitudes" on public.asistentes;
create policy "anon solo inserta emergencias o solicitudes" on public.asistentes
    for insert to anon with check (
        registro_manual = true and (
            (registrado = true and solicitud is null) or
            (registrado = false and solicitud = 'pendiente')
        )
    );
