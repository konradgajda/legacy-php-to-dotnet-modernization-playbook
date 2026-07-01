# Strangler Fig Approach

Use incremental replacement instead of a single cutover whenever possible.

## Core idea

Keep `LegacyApi` serving the full system while individual routes or behaviors are redirected to `TargetApi` in controlled stages.

## Benefits

- limits blast radius
- supports quick rollback
- allows migration order by risk rather than by repository structure
- makes evidence gathering practical
