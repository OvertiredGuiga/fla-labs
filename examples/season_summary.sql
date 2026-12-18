-- Histórico observado, não classificação oficial.
SELECT
    s.*,
    ROUND(100.0 * s.wins / NULLIF(s.matches_played, 0), 1) AS win_pct,
    ROUND(100.0 * s.points / NULLIF(3 * s.matches_played, 0), 1) AS points_pct,
    (
        SELECT GROUP_CONCAT(DISTINCT src.coverage_status)
        FROM sources AS src
        WHERE src.competition = s.competition AND src.season = s.season
    ) AS coverage_status
FROM season_summary AS s
ORDER BY s.season DESC, s.competition;
