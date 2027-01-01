CREATE TABLE IF NOT EXISTS public.workspaces (
 id text PRIMARY KEY, name text UNIQUE NOT NULL, created_at timestamptz DEFAULT now()
);
INSERT INTO public.workspaces (id,name) VALUES ('public','Kaggle apparel') ON CONFLICT DO NOTHING;
