CREATE ROLE zbx_monitor
    LOGIN
    PASSWORD 'lab-pg-monitor-only';

GRANT pg_monitor TO zbx_monitor;
GRANT CONNECT ON DATABASE cafeplanalto TO zbx_monitor;
