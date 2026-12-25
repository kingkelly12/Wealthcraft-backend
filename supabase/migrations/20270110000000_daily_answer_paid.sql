-- The Daily Money Question (app/game/daily_question.py): save an answer and pay its reward as one step.
-- They were two, so a payment that failed left an answered question that was never paid.
-- Safe to run again. Needs public.adjust_balance (supabase/schema.sql).

create or replace function public.daily_question_answer(
  p_user uuid, p_day date, p_number int, p_question text, p_choice int, p_correct boolean, p_amount numeric, p_reason text
) returns numeric                                -- the new balance
language plpgsql
security definer
set search_path = public
as $$
begin
  -- A second answer to the same day stops here (the primary key), before any money moves.
  insert into daily_question_answers (user_id, day, number, question_id, choice, correct)
  values (p_user, p_day, p_number, p_question, p_choice, p_correct);
  -- If this fails, the answer above is undone with it.
  return adjust_balance(p_user, p_amount, p_reason, 'daily_question');
end $$;
revoke all on function public.daily_question_answer(uuid, date, int, text, int, boolean, numeric, text) from public, anon, authenticated;
grant execute on function public.daily_question_answer(uuid, date, int, text, int, boolean, numeric, text) to service_role;
