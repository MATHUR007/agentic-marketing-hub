-- Knowledge graph as relational tables (entities + relations)
create table if not exists entities (
  id serial primary key,
  type text not null check (type in ('brand','product','audience','tone','rule','market')),
  name text not null unique,
  attrs jsonb not null default '{}'
);
create table if not exists relations (
  src int references entities(id) on delete cascade,
  rel text not null,
  dst int references entities(id) on delete cascade,
  primary key (src, rel, dst)
);
create table if not exists runs (
  id uuid primary key default gen_random_uuid(),
  brief text not null,
  status text not null default 'running' check (status in ('running','needs_review','approved','rejected','edited')),
  result jsonb,
  created_at timestamptz not null default now()
);
create table if not exists run_events (
  id bigserial primary key,
  run_id uuid references runs(id) on delete cascade,
  agent text not null, status text not null, attempt int not null default 0,
  data jsonb, created_at timestamptz not null default now()
);
create table if not exists approvals (
  id bigserial primary key,
  run_id uuid references runs(id) on delete cascade,
  action text not null check (action in ('approve','reject','edit')),
  edited jsonb, created_at timestamptz not null default now()
);
