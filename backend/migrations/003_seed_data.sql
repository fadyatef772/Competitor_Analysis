-- ============================================================================
-- 003_seed_data.sql
-- Optional: seed demo data for development.
-- Skip this in production. Replace the demo user UUID with a real one
-- after creating a test account via Supabase Auth.
-- ============================================================================

-- Replace this with an actual auth.users.id from your Supabase project
-- after signing up a test user via the frontend.
do $$
declare
  demo_user uuid;
  demo_job  uuid;
begin
  -- Pick the first user in the system (only useful in dev)
  select id into demo_user from public.profiles limit 1;
  if demo_user is null then
    raise notice 'No users found. Sign up a user first, then re-run this script.';
    return;
  end if;

  -- Create a completed demo job
  insert into public.scrape_jobs (user_id, category, hashtags, status, progress, started_at, completed_at)
  values (
    demo_user,
    'women',
    array['womensfashionegypt', 'hijabfashionegypt', 'fashionegypt'],
    'completed',
    100,
    now() - interval '2 hours',
    now() - interval '1 hour'
  )
  returning id into demo_job;

  -- Seed top brands
  insert into public.brands
    (user_id, job_id, username, full_name, biography, category, followers,
     score, rank, egypt_score, is_egypt, frequency, total_likes, total_comments,
     total_engagement, avg_engagement_rate, avg_likes_per_post)
  values
    (demo_user, demo_job, 'fashionista_eg', 'Fashionista Egypt', 'Cairo-based women fashion',
     'women', 85000, 92.10, 1, 0.900, true, 45, 16500, 2000, 18500, 2.1800, 366.7),
    (demo_user, demo_job, 'cairo_style', 'Cairo Style', 'Modest fashion · Cairo',
     'women', 62000, 87.40, 2, 0.850, true, 38, 12500, 1700, 14200, 1.9300, 328.9),
    (demo_user, demo_job, 'hijabcairo', 'Hijab Cairo', 'Hijab styling · Egypt',
     'women', 55000, 80.20, 3, 0.920, true, 29, 8400, 1400, 9800, 1.7800, 289.7),
    (demo_user, demo_job, 'nasr_fashion', 'Nasr Fashion', 'Women wear · Heliopolis',
     'women', 31000, 71.30, 4, 0.700, true, 21, 5800, 700, 6500, 1.6500, 276.2),
    (demo_user, demo_job, 'giza_glam', 'Giza Glam', 'Giza fashion store',
     'women', 22000, 62.00, 5, 0.820, true, 16, 3700, 400, 4100, 1.5900, 231.3);

  raise notice 'Seeded demo job % with 5 brands', demo_job;
end $$;
