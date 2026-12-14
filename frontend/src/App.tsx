import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type ListParams } from "./api";
import { TaskCard } from "./components/TaskCard";
import { TaskForm } from "./components/TaskForm";
import { STATUS_LABEL, type Status, type Task, type TaskInput } from "./types";

const SORTS: Record<string, { label: string; params: Pick<ListParams, "sortBy" | "order"> }> = {
  newest: { label: "Newest first", params: {} },
  dueAsc: { label: "Due soonest", params: { sortBy: "dueDate", order: "asc" } },
  dueDesc: { label: "Due latest", params: { sortBy: "dueDate", order: "desc" } },
  prioHigh: { label: "Highest priority", params: { sortBy: "priority", order: "desc" } },
  prioLow: { label: "Lowest priority", params: { sortBy: "priority", order: "asc" } },
};

type Editing = { task: Task | null } | null; // null = form closed

export default function App() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [filter, setFilter] = useState<Status | "all">("all");
  const [sort, setSort] = useState("newest");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<Editing>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.list({ status: filter === "all" ? undefined : filter, ...SORTS[sort].params });
      setTasks(data);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't load tasks.");
    } finally {
      setLoading(false);
    }
  }, [filter, sort]);

  useEffect(() => { load(); }, [load]);

  async function run(action: () => Promise<unknown>) {
    try {
      await action();
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "That didn't work. Try again.");
    }
  }

  const save = async (input: TaskInput) => {
    if (editing?.task) await api.update(editing.task.id, input);
    else await api.create(input);
    setEditing(null);
    await load();
  };

  return (
    <div className="app">
      <header className="top">
        <h1>Tasks</h1>
        <button className="btn" onClick={() => setEditing({ task: null })}>New task</button>
      </header>

      <div className="toolbar">
        <div className="filters" role="group" aria-label="Filter by status">
          {(["all", "todo", "in_progress", "done"] as const).map((f) => (
            <button key={f} className="chip" aria-pressed={filter === f} onClick={() => setFilter(f)}>
              {f === "all" ? "All" : STATUS_LABEL[f]}
            </button>
          ))}
        </div>
        <label className="sort">
          Sort
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            {Object.entries(SORTS).map(([key, s]) => <option key={key} value={key}>{s.label}</option>)}
          </select>
        </label>
      </div>

      {error && <p className="banner" role="alert">{error}</p>}

      {loading ? (
        <p className="empty">Loading tasks…</p>
      ) : tasks.length === 0 ? (
        <p className="empty">
          {filter === "all" ? "No tasks yet. Add your first one." : `Nothing marked "${STATUS_LABEL[filter]}".`}
        </p>
      ) : (
        <ul className="list">
          {tasks.map((t) => (
            <TaskCard
              key={t.id}
              task={t}
              onStatus={(task, status) => run(() => api.update(task.id, { status }))}
              onEdit={(task) => setEditing({ task })}
              onDelete={(task) => window.confirm(`Delete "${task.title}"?`) && run(() => api.remove(task.id))}
            />
          ))}
        </ul>
      )}

      {editing && <TaskForm task={editing.task} onSave={save} onClose={() => setEditing(null)} />}
    </div>
  );
}
