-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

-- Create index on updated_at
CREATE INDEX IF NOT EXISTS idx_users_updated_at ON users(updated_at);

-- Create watermarks table
CREATE TABLE IF NOT EXISTS watermarks (
    id SERIAL PRIMARY KEY,
    consumer_id VARCHAR(255) NOT NULL UNIQUE,
    last_exported_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

-- Seed data block (Idempotent)
DO $$
DECLARE
    row_count INT;
    i INT;
    v_created_at TIMESTAMP WITH TIME ZONE;
    v_updated_at TIMESTAMP WITH TIME ZONE;
    v_is_deleted BOOLEAN;
BEGIN
    SELECT COUNT(*) INTO row_count FROM users;
    
    IF row_count < 100000 THEN
        RAISE NOTICE 'Seeding database with 100,000 users...';
        
        -- Insert 100,000 records
        FOR i IN 1..100000 LOOP
            -- Generate a random timestamp within the last 30 days
            v_created_at := NOW() - ((random() * 30) * interval '1 day');
            
            -- updated_at is usually created_at or later. 
            -- We'll make some records updated after they were created.
            IF random() < 0.5 THEN
                v_updated_at := v_created_at + (random() * (NOW() - v_created_at));
            ELSE
                v_updated_at := v_created_at;
            END IF;
            
            -- ~2% soft deleted
            v_is_deleted := (random() < 0.02);
            
            INSERT INTO users (name, email, created_at, updated_at, is_deleted)
            VALUES (
                'User ' || i || '_' || (random() * 10000)::int,
                'user' || i || '_' || (random() * 1000000)::int || '@example.com',
                v_created_at,
                v_updated_at,
                v_is_deleted
            );
            
            IF i % 10000 = 0 THEN
                RAISE NOTICE 'Inserted % records...', i;
            END IF;
        END LOOP;
        
        RAISE NOTICE 'Database seeding completed successfully.';
    ELSE
        RAISE NOTICE 'Database already seeded (contains % records).', row_count;
    END IF;
END $$;
