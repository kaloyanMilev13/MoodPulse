-- MoodPulse Database Schema
-- Cybersecurity and Backend Development

-- 1. Users Table
-- Stores user account information and hashed passwords.

CREATE TABLE IF NOT EXISTS public.users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Devices Table
-- Stores registered devices and connects them to user accounts.
-- Devices are automatically deleted when their user account is deleted.

CREATE TABLE IF NOT EXISTS public.devices (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL,
    device_identifier VARCHAR(255) NOT NULL UNIQUE,
    device_name VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES public.users(id)
        ON DELETE CASCADE,
    CONSTRAINT devices_id_user_id_unique
        UNIQUE (id, user_id)
);

-- 3. Journal Entries Table
-- Stores personal journal entries linked to user accounts.
-- Journal entries are automatically deleted when their user account is deleted.

CREATE TABLE IF NOT EXISTS public.journal_entries (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES public.users(id)
        ON DELETE CASCADE
);

-- 4. Measurements Table
-- Stores sensor measurements linked to users and devices.
-- Measurements are automatically deleted when their user account is deleted.
-- Measurements must reference a device belonging to the same user.

CREATE TABLE IF NOT EXISTS public.measurements (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL,
    device_id BIGINT NOT NULL,
    measurement_type VARCHAR(50) NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(30) NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (device_id) REFERENCES public.devices(id),
    FOREIGN KEY (user_id) REFERENCES public.users(id)
        ON DELETE CASCADE,
    CONSTRAINT measurements_device_owner_fkey
        FOREIGN KEY (device_id, user_id)
        REFERENCES public.devices(id, user_id)
);