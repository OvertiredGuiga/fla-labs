-- Flamengo no Mundial 2025. "0" significa nenhum evento do tipo registrado
-- dentro desse recorte, não zero na temporada inteira.
WITH appearances AS (
    SELECT
        a.player_id,
        COUNT(*) AS appearances,
        SUM(a.starter) AS starts
    FROM player_appearances AS a
    JOIN matches AS m ON m.match_id = a.match_id
    WHERE m.competition = 'FIFA Club World Cup' AND m.season = 2025
    GROUP BY a.player_id
),
events AS (
    SELECT
        e.player_id,
        SUM(CASE WHEN e.event_type IN ('goal','penalty_goal') AND e.credited_team = 'Flamengo'
                 THEN 1 ELSE 0 END) AS goals_for_flamengo,
        SUM(CASE WHEN e.event_type = 'own_goal' THEN 1 ELSE 0 END) AS own_goals,
        SUM(CASE WHEN e.event_type = 'yellow_card' THEN 1 ELSE 0 END) AS recorded_yellow_cards,
        SUM(CASE WHEN e.event_type = 'red_card' THEN 1 ELSE 0 END) AS recorded_red_cards
    FROM player_events AS e
    JOIN matches AS m ON m.match_id = e.match_id
    WHERE m.competition = 'FIFA Club World Cup' AND m.season = 2025
    GROUP BY e.player_id
)
SELECT
    p.player_id, p.player, a.appearances, a.starts,
    COALESCE(e.goals_for_flamengo, 0) AS goals_for_flamengo,
    COALESCE(e.own_goals, 0) AS own_goals,
    COALESCE(e.recorded_yellow_cards, 0) AS recorded_yellow_cards,
    COALESCE(e.recorded_red_cards, 0) AS recorded_red_cards,
    p.source_url
FROM appearances AS a
JOIN players AS p ON p.player_id = a.player_id
LEFT JOIN events AS e ON e.player_id = a.player_id
ORDER BY goals_for_flamengo DESC, a.starts DESC, p.player_id;
