-- Últimos cinco jogos observados de cada competição e temporada.
SELECT
    competition, season, match_rank, date, opponent, venue_side,
    goals_for, goals_against, result, match_id, source_url
FROM recent_form
WHERE match_rank <= 5
ORDER BY season DESC, competition, match_rank;
