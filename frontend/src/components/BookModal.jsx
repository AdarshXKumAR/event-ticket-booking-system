import { useState } from "react";
import { X } from "lucide-react";

export default function BookModal({ event, onClose, onConfirm }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!event) return null;

  const maxSeats = event.available_seats;
  const total = (Number(event.ticket_price) * tickets).toFixed(2);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const parsed = Number(tickets);
    if (!Number.isInteger(parsed) || parsed < 1 || parsed > maxSeats) {
      setError(`Please select a whole number between 1 and ${maxSeats}`);
      return;
    }

    setSubmitting(true);
    try {
      await onConfirm(event.id, parsed);
      onClose();
    } catch (err) {
      setError(err.message || "Could not complete booking");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
              {event.event_code}
            </span>
            <h2 className="mt-0.5 text-xl font-bold text-slate-900">{event.name}</h2>
            <p className="text-sm text-slate-500">{event.venue}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
            aria-label="Close booking modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div className="rounded-xl bg-slate-50 p-4 text-sm">
            <div className="flex justify-between text-slate-600">
              <span>Price per ticket</span>
              <span className="font-semibold text-slate-900">${Number(event.ticket_price).toFixed(2)}</span>
            </div>
            <div className="mt-1.5 flex justify-between text-slate-600">
              <span>Available seats</span>
              <span className="font-semibold text-slate-900">{maxSeats}</span>
            </div>
          </div>

          <div>
            <label htmlFor="ticket-count" className="mb-1.5 block text-sm font-medium text-slate-700">
              Number of tickets
            </label>
            <input
              id="ticket-count"
              type="number"
              min={1}
              max={maxSeats}
              step={1}
              required
              value={tickets}
              onChange={(e) => setTickets(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <div className="flex items-center justify-between border-t border-slate-200 pt-4">
            <span className="text-sm font-medium text-slate-600">Total price</span>
            <span className="text-xl font-bold text-indigo-600">${total}</span>
          </div>

          <div className="flex justify-end gap-2 pt-2">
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
              {submitting ? "Booking..." : "Confirm Booking"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
