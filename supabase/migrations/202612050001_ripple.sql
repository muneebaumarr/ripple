-- Apply with the database owner. Browser roles cannot access workflow storage.
begin;
create schema ripple;
revoke all on schema ripple from public, anon, authenticated;
create role ripple_runtime nologin;
grant usage on schema ripple to ripple_runtime;

create table ripple.actor_profiles (
    id uuid primary key references auth.users(id),
    role text not null check (role in ('donor', 'patient', 'hospital', 'admin'))
);

create function ripple.initialize_profile() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    insert into ripple.actor_profiles (id, role)
    values (new.id, case when new.raw_user_meta_data->>'role' = 'donor' then 'donor' else 'patient' end);
    return new;
end;
$$;
revoke all on function ripple.initialize_profile() from public, anon, authenticated;
create trigger ripple_initialize_profile after insert on auth.users
for each row execute function ripple.initialize_profile();
insert into ripple.actor_profiles (id, role)
select id, 'patient' from auth.users on conflict do nothing;

create table ripple.hospitals (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id)
);
create table ripple.donors (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    owner_id uuid generated always as ((payload->>'id')::uuid) stored not null
);
create table ripple.requests (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    patient_id uuid generated always as ((payload->>'patient_id')::uuid) stored not null,
    hospital_id uuid generated always as ((payload->>'hospital_id')::uuid) stored not null,
    check ((payload->>'quantity')::int > 0),
    check ((payload->>'status') in ('submitted','verified','rejected','cancelled','fulfilled'))
);
create table ripple.inventory (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    hospital_id uuid generated always as ((payload->>'hospital_id')::uuid) stored not null,
    reservation_request_id uuid generated always as ((payload->>'reservation_request_id')::uuid) stored,
    donation_id uuid generated always as ((payload->>'donation_id')::uuid) stored,
    trace_code text generated always as (payload->>'trace_code') stored not null,
    check ((payload->>'state') in ('available','reserved','used')),
    check (((payload->>'state') = 'available') = (reservation_request_id is null))
);
create unique index ripple_inventory_trace on ripple.inventory (hospital_id, lower(trace_code));
create table ripple.plans (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    request_id uuid generated always as ((payload->>'request_id')::uuid) stored not null,
    donor_id uuid generated always as ((payload->>'donor_id')::uuid) stored not null,
    approved_by uuid generated always as ((payload->>'approved_by')::uuid) stored
);
create table ripple.invitations (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    plan_id uuid generated always as ((payload->>'plan_id')::uuid) stored not null,
    request_id uuid generated always as ((payload->>'request_id')::uuid) stored not null,
    donor_id uuid generated always as ((payload->>'donor_id')::uuid) stored not null,
    eligibility_by uuid generated always as ((payload->>'eligibility_by')::uuid) stored,
    unique (plan_id),
    unique (request_id, donor_id),
    check ((payload->>'quantity')::int > 0)
);
create table ripple.donations (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    invitation_id uuid generated always as ((payload->>'invitation_id')::uuid) stored not null,
    request_id uuid generated always as ((payload->>'request_id')::uuid) stored not null,
    donor_id uuid generated always as ((payload->>'donor_id')::uuid) stored not null,
    unit_id uuid generated always as ((payload->>'unit_id')::uuid) stored not null,
    verifier_id uuid generated always as ((payload->>'verifier_id')::uuid) stored not null,
    unique (invitation_id),
    unique (unit_id)
);
create table ripple.utilizations (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    unit_id uuid generated always as ((payload->>'unit_id')::uuid) stored not null,
    request_id uuid generated always as ((payload->>'request_id')::uuid) stored not null,
    verifier_id uuid generated always as ((payload->>'verifier_id')::uuid) stored not null,
    unique (unit_id)
);
create table ripple.audit (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    actor_id uuid generated always as ((payload->>'actor_id')::uuid) stored not null
);
create table ripple.receipts (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id)
);
create table ripple.agent_runs (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    request_id uuid generated always as ((payload->>'request_id')::uuid) stored not null,
    unique (request_id),
    check (jsonb_typeof(payload->'actions') = 'array' and jsonb_typeof(payload->'events') = 'array')
);
create table ripple.gratitude (
    id uuid primary key,
    payload jsonb not null check (payload ? 'id' and (payload->>'id')::uuid is not distinct from id),
    utilization_id uuid generated always as ((payload->>'id')::uuid) stored not null,
    reviewed_by uuid generated always as ((payload->>'reviewed_by')::uuid) stored,
    check ((payload->>'status') in ('pending','approved','rejected'))
);
create table ripple.hospital_staff (
    actor_id uuid primary key references ripple.actor_profiles(id),
    hospital_id uuid not null references ripple.hospitals(id),
    qualified boolean not null default false
);
create index on ripple.hospital_staff (hospital_id);
alter table ripple.donors add foreign key (owner_id) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.donors (owner_id);
alter table ripple.requests add foreign key (patient_id) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.requests (patient_id);
alter table ripple.requests add foreign key (hospital_id) references ripple.hospitals(id) deferrable initially deferred;
create index on ripple.requests (hospital_id);
alter table ripple.inventory add foreign key (hospital_id) references ripple.hospitals(id) deferrable initially deferred;
create index on ripple.inventory (hospital_id);
alter table ripple.inventory add foreign key (reservation_request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.inventory (reservation_request_id);
alter table ripple.inventory add foreign key (donation_id) references ripple.donations(id) deferrable initially deferred;
create index on ripple.inventory (donation_id);
alter table ripple.plans add foreign key (request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.plans (request_id);
alter table ripple.plans add foreign key (donor_id) references ripple.donors(id) deferrable initially deferred;
create index on ripple.plans (donor_id);
alter table ripple.plans add foreign key (approved_by) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.plans (approved_by);
alter table ripple.invitations add foreign key (plan_id) references ripple.plans(id) deferrable initially deferred;
create index on ripple.invitations (plan_id);
alter table ripple.invitations add foreign key (request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.invitations (request_id);
alter table ripple.invitations add foreign key (donor_id) references ripple.donors(id) deferrable initially deferred;
create index on ripple.invitations (donor_id);
alter table ripple.invitations add foreign key (eligibility_by) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.invitations (eligibility_by);
alter table ripple.donations add foreign key (invitation_id) references ripple.invitations(id) deferrable initially deferred;
create index on ripple.donations (invitation_id);
alter table ripple.donations add foreign key (request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.donations (request_id);
alter table ripple.donations add foreign key (donor_id) references ripple.donors(id) deferrable initially deferred;
create index on ripple.donations (donor_id);
alter table ripple.donations add foreign key (unit_id) references ripple.inventory(id) deferrable initially deferred;
create index on ripple.donations (unit_id);
alter table ripple.donations add foreign key (verifier_id) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.donations (verifier_id);
alter table ripple.utilizations add foreign key (unit_id) references ripple.inventory(id) deferrable initially deferred;
create index on ripple.utilizations (unit_id);
alter table ripple.utilizations add foreign key (request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.utilizations (request_id);
alter table ripple.utilizations add foreign key (verifier_id) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.utilizations (verifier_id);
alter table ripple.audit add foreign key (actor_id) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.audit (actor_id);
alter table ripple.agent_runs add foreign key (request_id) references ripple.requests(id) deferrable initially deferred;
create index on ripple.agent_runs (request_id);
alter table ripple.gratitude add foreign key (utilization_id) references ripple.utilizations(id) deferrable initially deferred;
create index on ripple.gratitude (utilization_id);
alter table ripple.gratitude add foreign key (reviewed_by) references ripple.actor_profiles(id) deferrable initially deferred;
create index on ripple.gratitude (reviewed_by);
alter table ripple.hospitals enable row level security;
grant select, insert, update on ripple.hospitals to ripple_runtime;
create policy runtime_access on ripple.hospitals to ripple_runtime using (true) with check (true);
alter table ripple.donors enable row level security;
grant select, insert, update on ripple.donors to ripple_runtime;
create policy runtime_access on ripple.donors to ripple_runtime using (true) with check (true);
alter table ripple.requests enable row level security;
grant select, insert, update on ripple.requests to ripple_runtime;
create policy runtime_access on ripple.requests to ripple_runtime using (true) with check (true);
alter table ripple.inventory enable row level security;
grant select, insert, update on ripple.inventory to ripple_runtime;
create policy runtime_access on ripple.inventory to ripple_runtime using (true) with check (true);
alter table ripple.plans enable row level security;
grant select, insert, update on ripple.plans to ripple_runtime;
create policy runtime_access on ripple.plans to ripple_runtime using (true) with check (true);
alter table ripple.invitations enable row level security;
grant select, insert, update on ripple.invitations to ripple_runtime;
create policy runtime_access on ripple.invitations to ripple_runtime using (true) with check (true);
alter table ripple.donations enable row level security;
grant select, insert, update on ripple.donations to ripple_runtime;
create policy runtime_access on ripple.donations to ripple_runtime using (true) with check (true);
alter table ripple.utilizations enable row level security;
grant select, insert, update on ripple.utilizations to ripple_runtime;
create policy runtime_access on ripple.utilizations to ripple_runtime using (true) with check (true);
alter table ripple.audit enable row level security;
grant select, insert, update on ripple.audit to ripple_runtime;
create policy runtime_access on ripple.audit to ripple_runtime using (true) with check (true);
alter table ripple.receipts enable row level security;
grant select, insert, update on ripple.receipts to ripple_runtime;
create policy runtime_access on ripple.receipts to ripple_runtime using (true) with check (true);
alter table ripple.agent_runs enable row level security;
grant select, insert, update on ripple.agent_runs to ripple_runtime;
create policy runtime_access on ripple.agent_runs to ripple_runtime using (true) with check (true);
alter table ripple.gratitude enable row level security;
grant select, insert, update on ripple.gratitude to ripple_runtime;
create policy runtime_access on ripple.gratitude to ripple_runtime using (true) with check (true);
alter table ripple.actor_profiles enable row level security;
grant select on ripple.actor_profiles to ripple_runtime;
create policy runtime_access on ripple.actor_profiles for select to ripple_runtime using (true);
alter table ripple.hospital_staff enable row level security;
grant select on ripple.hospital_staff to ripple_runtime;
create policy runtime_access on ripple.hospital_staff for select to ripple_runtime using (true);
commit;
