-- Rung 5: storage moves from Airtable to Supabase (Postgres).
-- Run this once in the Supabase SQL Editor for your project (Dashboard ->
-- SQL Editor -> New query -> paste -> Run). This app does not run
-- migrations automatically.

-- Enables the pgvector extension so a column can hold fixed-length float
-- vectors and later be queried with vector similarity operators.
create extension if not exists vector;

create table if not exists briefs (
    id bigint generated always as identity primary key,
    headline text not null,
    category text not null,
    asset_class text not null,
    market_relevance text,
    source_link text,
    date date,

    -- 768 dimensions. Gemini's current embedding model (gemini-embedding-001)
    -- defaults to 3072-dim output, but supports scaling down via an
    -- `output_dimensionality` request parameter (128-3072; Google recommends
    -- 768, 1536, or 3072). Whatever generates embeddings into this column
    -- (not built yet -- that's the next step) must explicitly request
    -- output_dimensionality: 768, or its vectors won't fit here.
    embedding vector(768),

    created_at timestamptz not null default now()
);
