-- Histórico por competição da mesma pessoa, com recortes e licenças separados.
-- Troque o ID pelo encontrado em player_identity_links ou na própria visão.
SELECT
  player_id,
  competition,
  season,
  COUNT(*) AS games_with_player_record,
  SUM(started) AS recorded_starts,
  SUM(goals) AS goals_in_scope,
  SUM(yellow_cards) AS yellow_cards_with_confirmed_coverage,
  SUM(recorded_yellow_cards) AS observed_yellow_cards,
  source_layer,
  coverage_scope
FROM player_match_observations
WHERE player_id = 'flamengo-danilo'
GROUP BY player_id, competition, season, source_layer, coverage_scope
ORDER BY season, competition;
