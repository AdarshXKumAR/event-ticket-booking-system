import { useState } from "react";
import { X } from "lucide-react";

function toLocalInputValue(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString.endsWith("Z") ? isoString : `${isoString}Z`);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`;
}

export default function EventFormModal({ initialEvent, onClose, onSubmit }) {
  const isEditing = Boolean(initialEvent);
  const [form, setForm] = useState({
    event_code: initialEvent?.event_code || "",
    name: initialEvent?.name || "",
    venue: initialEvent?.venue || "",
    category: initialEvent?.category || "concert",
    event_datetime: toLocalInputValue(initialEvent?.event_datetime) || "",
    ticket_price: initialEvent?.ticket_price ?? "49.99",
    available_seats: initialEvent?.available_seats ?? 50,
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    const seats = Number(form.available_seats);
    if (!Number.isInteger(seats) || seats < 0) {
      setError("Available seats must be a non-negative whole number");
      return;
    }

    const parsedDate = new Date(form.event_datetime);
    if (Number.isNaN(parsedDate.getTime())) {
      setError("Please select a valid event date and time");
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit({
        event_code: form.event_code.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category.trim(),
        event_datetime: parsedDate.toISOString(),
        ticket_price: Number(form.ticket_price).toFixed(2),
        available_seats: seats,
      });
      onClose();
    } catch (err) {
      setError(err.message || "Failed to save event");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900">
            {isEditing ? "Update Event" : "Create New Event"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Event Code</label>
              <input
                type="text"
                required
                value={form.event_code}
                onChange={handleChange("event_code")}
                placeholder="CONF-2026"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Category</label>
              <select
                value={form.category}
                onChange={handleChange("category")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              >
                <option value="concert">Concert</option>
                <option value="conference">Conference</option>
                <option value="sports">Sports</option>
                <option value="theatre">Theatre</option>
                <option value="workshop">Workshop</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Event Name</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={handleChange("name")}
              placeholder="React & FastAPI Summit"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Venue</label>
            <input
              type="text"
              required
              value={form.venue}
              onChange={handleChange("venue")}
              placeholder="Grand Convention Center"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="sm:col-span-1">
              <label className="mb-1 block text-sm font-medium text-slate-700">Ticket Price ($)</label>
              <input
                type="number"
                min="0"
                step="0.01"
                required
                value={form.ticket_price}
                onChange={handleChange("ticket_price")}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="sm:col-span-1">
              <label className="mb-1 block text-sm font-medium text-slate-700">Seats</label>
              <input
                type="number"
                min="0"
                step="1"
                required
                value={form.available_seats}
                onChange={handleChange("available_seats")}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="sm:col-span-1">
              <label className="mb-1 block text-sm font-medium text-slate-700">Date & Time</label>
              <input
                type="datetime-local"
                required
                value={form.event_datetime}
                onChange={handleChange("event_datetime")}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting ? "Saving..." : isEditing ? "Save Changes" : "Create Event"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
