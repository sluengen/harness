# Opening a project, when more than one could be

Read this when `queue.project_field` names a field, so the queue spans more than
one project.

Opening a project that has nothing in flight counts against
`queue.active_projects`; where that bound is reached, pull only into projects
already active. Where a slot is free and the bound is not reached, rank the
closed projects **by their own best candidate**: take each one's highest-ranked
eligible Backlog ticket, rank those candidates against each other by the
ranking in `SKILL.md`, and open the project whose candidate wins. One ordering,
reused — a second tie-breaker invented here is a second thing to keep true, and
two ticks deciding this differently is the whole failure.
