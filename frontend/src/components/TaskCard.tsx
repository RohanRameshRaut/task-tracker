import { describeDue } from "../dates";
import { PRIORITY_LABEL, STATUS_LABEL, type Status, type Task } from "../types";

const STATUSES: Status[] = ["todo", "in_progress", "done"];

interface Props {
  task: Task;
  onStatus: (task: Task, status: Status) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
}

export function TaskCard({ task, onStatus, onEdit, onDelete }: Props) {
  const due = task.dueDate ? describeDue(task.dueDate, task.status) : null;

  return (
    <li className={`card priority-${task.priority} status-${task.status}`}>
      <div className="card-main">
        <div className="card-head">
          <h2 className="card-title">{task.title}</h2>
          <span className={`badge badge-${task.priority}`}>{PRIORITY_LABEL[task.priority]} priority</span>
        </div>
        {task.description && <p className="card-desc">{task.description}</p>}
      </div>

      <div className="card-actions">
        <div className="segmented" role="group" aria-label={`Status for ${task.title}`}>
          {STATUSES.map((s) => (
            <button
              key={s}
              type="button"
              className={`seg seg-${s}`}
              aria-pressed={task.status === s}
              onClick={() => task.status !== s && onStatus(task, s)}
            >
              {STATUS_LABEL[s]}
            </button>
          ))}
        </div>
        <div className="card-buttons">
          <button type="button" className="link" onClick={() => onEdit(task)}>Edit</button>
          <button type="button" className="link danger" onClick={() => onDelete(task)}>Delete</button>
        </div>
      </div>
      {due && <div className="card-footer"><span className="due-icon" aria-hidden="true">◷</span><span className={`due due-${due.tone}`} aria-label={`Due date: ${due.label}`}>{due.label}</span></div>}
    </li>
  );
}
