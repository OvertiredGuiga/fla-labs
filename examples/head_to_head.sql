-- Retrospecto por adversário no Brasileirão e dentro da amostra.
-- Agrupa pela grafia de origem; normalize aliases à parte antes de unir clubes.
-- Para um rival específico, adicione AND opponent = '...' usando o nome da tabela.
SELECT
    opponent,
    COUNT(*) AS matches_played,
    SUM(CASE WHEN result = 'W' THEN 1 ELSE 0 END) AS wins,
    SUM(CASE WHEN result = 'D' THEN 1 ELSE 0 END) AS draws,
    SUM(CASE WHEN result = 'L' THEN 1 ELSE 0 END) AS losses,
    SUM(goals_for) AS goals_for,
    SUM(goals_against) AS goals_against,
    MIN(date) AS first_date,
    MAX(date) AS last_date
FROM matches
WHERE competition = 'Brasileirão Série A'
GROUP BY opponent
ORDER BY matches_played DESC, opponent;
