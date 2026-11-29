-- Profile photos: limits on what can be uploaded, and links nobody else controls.
-- Safe to run more than once.

-- 1. The avatars bucket takes images only, up to 5 MB (the app checks the same size first).
--    Before this, any file of any size could be put in your own folder and served from our address.
update storage.buckets
set file_size_limit = 5 * 1024 * 1024,
    allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp']
where id = 'avatars';

-- 2. Listing files: your own folder only. Public links keep working without this policy (the
--    bucket is public), but "for select using (bucket_id = 'avatars')" let any player list every
--    folder, which is every player's id. Deleting an old photo needs select on it, so owners keep it.
drop policy if exists "avatars public read" on storage.objects;
drop policy if exists "avatars owner read" on storage.objects;
create policy "avatars owner read" on storage.objects for select to authenticated
  using (bucket_id = 'avatars' and auth.uid()::text = (storage.foldername(name))[1]);

-- 3. Picture links saved before the server checked them: keep the player's own uploads and Google
--    pictures, clear anything else (other phones would load it). Cleared players show their character.
update public.profiles
set profile_picture_url = null
where profile_picture_url is not null
  and not (
    profile_picture_url ~ ('^https://[a-z0-9]+\.supabase\.co/storage/v1/object/public/avatars/' || user_id::text || '/[^/]+$')
    or profile_picture_url ~ '^https://([a-z0-9-]+\.)*googleusercontent\.com/'
  );
