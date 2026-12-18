-- Aproveitamento descreve somente os jogos observados, não a tabela oficial.
SELECT
    season, venue_side,
    COUNT(*) AS matches_played,
    SUM(CASE result WHEN 'W' THEN 3 WHEN 'D' THEN 1 ELSE 0 END) AS points,
    COUNT(*) * 3 AS possible_points,
    ROUND(100.0 * SUM(CASE result WHEN 'W' THEN 3 WHEN 'D' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*) * 3, 0), 1) AS points_pct,
    (SELECT GROUP_CONCAT(DISTINCT s.coverage_status)
     FROM sources AS s
     WHERE s.competition = m.competition AND s.season = m.season) AS coverage_status
FROM matches AS m
WHERE competition = 'Brasileirão Série A'
GROUP BY competition, season, venue_side
ORDER BY season DESC, CASE venue_side WHEN 'home' THEN 0 ELSE 1 END;
