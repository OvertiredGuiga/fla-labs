-- Participação observada, sem supor elenco/inscrição/disponibilidade histórica.
-- Uma linha por jogador observado em cada fonte/recorte. As linhas no_player_data
-- descrevem só o calendário, com player_id, jogos individuais e percentual NULL.
-- Para consultar um atleta, adicione WHERE player_id = 'flamengo-jorginho'
-- no SELECT final, antes do ORDER BY. Não some linhas de fontes diferentes.
WITH exact_observations AS (
    SELECT o.*
    FROM player_match_observations AS o
    JOIN all_match_results AS m
      ON m.match_id = o.match_id AND m.competition = o.competition AND m.season = o.season
),
team_campaign AS (
    SELECT m.competition, m.season, COUNT(DISTINCT m.match_id) AS campaign_team_games_in_results,
           CASE WHEN COUNT(DISTINCT m.source_id) = 1
                  AND COUNT(DISTINCT s.expected_flamengo_matches) = 1
                  AND MIN(s.expected_flamengo_matches) = COUNT(DISTINCT m.match_id)
                  AND MIN(s.coverage_status) = 'complete'
                THEN 'complete'
                WHEN MIN(s.coverage_status) = 'partial' THEN 'partial'
                ELSE 'not_declared' END AS team_calendar_coverage
    FROM all_match_results AS m
    LEFT JOIN sources AS s ON m.source_dataset = 'matches' AND m.source_id = s.source_id
    GROUP BY m.competition, m.season
),
scope_games AS (
    -- Conte a equipe a partir de todos os registros do recorte, não só do atleta selecionado.
    SELECT competition, season, source_layer, coverage_scope, match_id,
           MIN(CASE WHEN appearance_coverage = 'complete' THEN 1 ELSE 0 END) AS appearances_complete
    FROM exact_observations
    GROUP BY competition, season, source_layer, coverage_scope, match_id
),
scope_team AS (
    SELECT competition, season, source_layer, coverage_scope,
           COUNT(DISTINCT match_id) AS scope_team_games,
           COUNT(DISTINCT CASE WHEN appearances_complete = 1 THEN match_id END)
               AS scope_games_with_complete_appearances
    FROM scope_games
    GROUP BY competition, season, source_layer, coverage_scope
),
participants AS (
    SELECT competition, season, source_layer, coverage_scope, player_id,
           MIN(player_name) AS player_name,
           COUNT(DISTINCT match_id) AS observed_player_games
    FROM exact_observations
    GROUP BY competition, season, source_layer, coverage_scope, player_id
)
SELECT CASE WHEN p.player_id IS NOT NULL THEN 'player_observed' ELSE 'no_player_data' END AS row_kind,
       c.competition, c.season, t.source_layer, t.coverage_scope, p.player_id, p.player_name,
       p.observed_player_games, t.scope_team_games, t.scope_games_with_complete_appearances,
       c.campaign_team_games_in_results, c.team_calendar_coverage,
       CASE WHEN t.scope_team_games > 0 AND t.scope_games_with_complete_appearances = t.scope_team_games
            THEN ROUND(100.0 * p.observed_player_games / t.scope_team_games, 2) END AS observed_share_in_scope_pct,
       CASE WHEN t.scope_team_games IS NULL THEN NULL
            WHEN c.team_calendar_coverage = 'complete'
                 AND t.scope_games_with_complete_appearances = c.campaign_team_games_in_results THEN 1
            ELSE 0 END AS has_full_campaign_player_coverage,
       CASE WHEN t.scope_team_games IS NULL
            THEN 'Sem dados individuais neste recorte; o calendário não indica se alguém jogou.'
            WHEN c.team_calendar_coverage = 'complete'
                 AND t.scope_games_with_complete_appearances = c.campaign_team_games_in_results
            THEN 'Denominador: todos os jogos do Flamengo na campanha, não os jogos em que o atleta era elegível.'
            WHEN t.scope_games_with_complete_appearances = t.scope_team_games
            THEN 'Denominador: somente os jogos cobertos pela fonte individual; não representa a campanha inteira.'
            ELSE 'A cobertura de participantes é incompleta neste recorte; não há percentual confirmado.'
       END AS coverage_warning
FROM team_campaign AS c
LEFT JOIN scope_team AS t USING (competition, season)
LEFT JOIN participants AS p ON p.competition = c.competition AND p.season = c.season
                           AND p.source_layer = t.source_layer AND p.coverage_scope = t.coverage_scope
ORDER BY c.season DESC, c.competition, t.source_layer, p.player_id;
