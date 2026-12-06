-- MoodPulse account deletion migration.
-- Updates existing databases without deleting user records.

BEGIN;

-- Enable cascading deletion for registered devices.
ALTER TABLE public.devices
DROP CONSTRAINT IF EXISTS devices_user_id_fkey;

ALTER TABLE public.devices
ADD CONSTRAINT devices_user_id_fkey
FOREIGN KEY (user_id)
REFERENCES public.users(id)
ON DELETE CASCADE;

-- Enable cascading deletion for journal entries.
ALTER TABLE public.journal_entries
DROP CONSTRAINT IF EXISTS journal_entries_user_id_fkey;

ALTER TABLE public.journal_entries
ADD CONSTRAINT journal_entries_user_id_fkey
FOREIGN KEY (user_id)
REFERENCES public.users(id)
ON DELETE CASCADE;

-- Enable cascading deletion for measurements.
ALTER TABLE public.measurements
DROP CONSTRAINT IF EXISTS measurements_user_id_fkey;

ALTER TABLE public.measurements
ADD CONSTRAINT measurements_user_id_fkey
FOREIGN KEY (user_id)
REFERENCES public.users(id)
ON DELETE CASCADE;

-- Enable cascading deletion for bracelet readings.
ALTER TABLE public.readings
DROP CONSTRAINT IF EXISTS readings_user_id_fkey;

ALTER TABLE public.readings
ADD CONSTRAINT readings_user_id_fkey
FOREIGN KEY (user_id)
REFERENCES public.users(id)
ON DELETE CASCADE;

-- Ensure measurements belong to the correct device owner.
ALTER TABLE public.measurements
DROP CONSTRAINT IF EXISTS measurements_device_owner_fkey;

ALTER TABLE public.devices
DROP CONSTRAINT IF EXISTS devices_id_user_id_unique;

ALTER TABLE public.devices
ADD CONSTRAINT devices_id_user_id_unique
UNIQUE (id, user_id);

ALTER TABLE public.measurements
ADD CONSTRAINT measurements_device_owner_fkey
FOREIGN KEY (device_id, user_id)
REFERENCES public.devices(id, user_id);

COMMIT;