-- One roommate per spare bedroom (studios and one-beds still take one): a leaseholder can now have several active roommates.
-- A roommate still lives in one place only, and the rent splits evenly (rent_share per roommate).
drop index if exists public.roommates_active_leaseholder;
create index if not exists roommates_leaseholder_status_idx on public.roommates (leaseholder_id, status);
