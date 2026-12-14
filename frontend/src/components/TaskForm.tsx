import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "../api";
import { PRIORITY_LABEL, STATUS_LABEL, type Priority, type Status, type Task, type TaskInput } from "../types";

interface Props {
  task: Task | null; // null = creating
  onSave: (input: TaskInput) => Promise<void>;
  onClose: () => void;
}

export function TaskForm({ task, onSave, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [title, setTitle] = useState(task?.title ?? "");
  const [description, setDescription] = useState(task?.description ?? "");
  const [status, setStatus] = useState<Status>(task?.status ?? "todo");
  const [priority, setPriority] = useState<Priority>(task?.priority ?? "medium");
  const [dueDate, setDueDate] = useState(task?.dueDate ?? "");
  const [errors, setErrors] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setErrors([]);
    try {
      await onSave({
        title,
        description: description.trim() || null,
        status,
        priority,
        dueDate: dueDate || null,
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors(err.details.length ? err.details.map((d) => `${d.field}: ${d.message}`) : [err.message]);
      } else {
        setErrors(["Something went wrong. Try again."]);
      }
      setSaving(false);
    }
  }

  return (
    <dialog ref={dialog} className="dialog" onCancel={onClose} onClose={onClose}>
      <form onSubmit={submit} className="form">
        <h2>{task ? "Edit task" : "New task"}</h2>

        <label>
          Title
          <input value={title} maxLength={100} required autoFocus onChange={(e) => setTitle(e.target.value)} />
        </label>

        <label>
          Description
          <textarea value={description} maxLength={500} rows={3} onChange={(e) => setDescription(e.target.value)} />
          <span className="hint">{description.length}/500</span>
        </label>

        <div className="row">
          <label>
            Priority
            <select value={priority} onChange={(e) => setPriority(e.target.value as Priority)}>
              {(Object.keys(PRIORITY_LABEL) as Priority[]).map((p) => (
                <option key={p} value={p}>{PRIORITY_LABEL[p]}</option>
              ))}
            </select>
          </label>
          <label>
            Status
            <select value={status} onChange={(e) => setStatus(e.target.value as Status)}>
              {(Object.keys(STATUS_LABEL) as Status[]).map((s) => (
                <option key={s} value={s}>{STATUS_LABEL[s]}</option>
              ))}
            </select>
          </label>
        </div>

        <label>
          Due date
          <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        </label>

        {errors.length > 0 && (
          <ul className="form-errors" role="alert">
            {errors.map((m) => <li key={m}>{m}</li>)}
          </ul>
        )}

        <div className="form-actions">
          <button type="button" className="btn btn-quiet" onClick={() => dialog.current?.close()}>Cancel</button>
          <button type="submit" className="btn" disabled={saving}>{task ? "Save changes" : "Add task"}</button>
        </div>
      </form>
    </dialog>
  );
}
