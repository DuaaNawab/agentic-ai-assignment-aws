-- Run as the admin user (appadmin) on database agentdb
CREATE ROLE agent_app LOGIN;          -- then: \password agent_app

CREATE TABLE tasks (
  id SERIAL PRIMARY KEY,
  title TEXT NOT NULL,
  course TEXT,
  due_date DATE,
  status TEXT NOT NULL DEFAULT 'Pending',
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE agent_runs (
  id SERIAL PRIMARY KEY,
  user_request TEXT NOT NULL,
  tool_used TEXT,
  tool_args TEXT,
  result TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

GRANT CONNECT ON DATABASE agentdb TO agent_app;
GRANT USAGE ON SCHEMA public TO agent_app;
GRANT SELECT, INSERT, UPDATE ON tasks TO agent_app;
GRANT SELECT, INSERT ON agent_runs TO agent_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO agent_app;
