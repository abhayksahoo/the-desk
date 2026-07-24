-- Rung 5, step 3: powers the /ask endpoint's similarity search.
-- Run this once in the Supabase SQL Editor, same as 001_create_briefs.sql.

-- PostgREST (Supabase's REST layer) can't express a custom "order by vector
-- distance" query through its normal filter/order query-string vocabulary, so
-- the search itself lives here as a database function and gets called via
-- RPC (POST /rest/v1/rpc/match_briefs) instead of the usual table endpoint.
--
-- `<=>` is pgvector's cosine distance operator: 0 = same meaning, up to 2 =
-- opposite. Ordering by it ascending and limiting to match_count gives the
-- closest rows first. `1 - distance` is returned as "similarity" purely so
-- higher = more similar, which reads more intuitively than the raw distance.
create or replace function match_briefs(
    query_embedding vector(768),
    match_count int default 5
)
returns table (
    id bigint,
    headline text,
    category text,
    asset_class text,
    market_relevance text,
    source_link text,
    date date,
    similarity float
)
language sql stable
as $$
    select
        id,
        headline,
        category,
        asset_class,
        market_relevance,
        source_link,
        date,
        1 - (embedding <=> query_embedding) as similarity
    from briefs
    where embedding is not null
    order by embedding <=> query_embedding
    limit match_count;
$$;
