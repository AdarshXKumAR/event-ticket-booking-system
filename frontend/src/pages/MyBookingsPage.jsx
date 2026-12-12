import { useEffect, useState } from "react";
import { Calendar, MapPin, Ticket, XCircle } from "lucide-react";
import { bookingsApi } from "../api/client";

function parseUtcDate(isoString) {
  if (!isoString) return new Date(0);
  const hasZone = isoString.endsWith("Z") || /[+-]\d{2}:\d{2}$/.test(isoString);
  return new Date(hasZone ? isoString : `${isoString}Z`);
}

function formatDateTime(isoString) {
  return parseUtcDate(isoString).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function MyBookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: "", message: "" });
  const [cancellingId, setCancellingId] = useState(null);

  const loadBookings = async () => {
    setLoading(true);
    try {
      const data = await bookingsApi.myBookings();
      setBookings(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message || "Failed to load bookings" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBookings();
  }, []);

  const handleCancel = async (bookingId) => {
    setBanner({ type: "", message: "" });
    setCancellingId(bookingId);
    try {
      await bookingsApi.cancel(bookingId);
      setBanner({ type: "success", message: "Booking cancelled and seats restored." });
      await loadBookings();
    } catch (err) {
      setBanner({ type: "error", message: err.message || "Unable to cancel booking" });
    } finally {
      setCancellingId(null);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
        <p className="mt-1 text-sm text-slate-500">
          Review your reservations or cancel upcoming bookings before the event starts.
        </p>
      </div>

      {banner.message && (
        <div
          className={`mt-6 rounded-xl border px-4 py-3 text-sm ${
            banner.type === "error"
              ? "border-red-200 bg-red-50 text-red-700"
              : "border-emerald-200 bg-emerald-50 text-emerald-800"
          }`}
        >
          {banner.message}
        </div>
      )}

      {loading ? (
        <div className="mt-10 text-center text-sm text-slate-500">Loading your bookings...</div>
      ) : bookings.length === 0 ? (
        <div className="mt-10 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <Ticket className="mx-auto h-8 w-8 text-slate-400" />
          <p className="mt-2 text-base font-semibold text-slate-700">No bookings yet</p>
          <p className="mt-1 text-sm text-slate-500">
            Browse Upcoming Events to book your first ticket.
          </p>
        </div>
      ) : (
        <div className="mt-6 space-y-4">
          {bookings.map((booking) => {
            const eventStarted = booking.event
              ? parseUtcDate(booking.event.event_datetime) <= new Date()
              : false;
            const canCancel = booking.status === "CONFIRMED" && !eventStarted;

            return (
              <div
                key={booking.id}
                className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        booking.status === "CONFIRMED"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-700"
                      }`}
                    >
                      {booking.status}
                    </span>
                    {booking.event && (
                      <span className="font-mono text-xs text-slate-400">
                        {booking.event.event_code}
                      </span>
                    )}
                  </div>

                  <h3 className="text-lg font-bold text-slate-900">
                    {booking.event ? booking.event.name : `Event #${booking.event_id}`}
                  </h3>

                  {booking.event && (
                    <div className="flex flex-wrap gap-4 text-sm text-slate-600">
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="h-4 w-4 text-slate-400" />
                        {booking.event.venue}
                      </span>
                      <span className="inline-flex items-center gap-1.5">
                        <Calendar className="h-4 w-4 text-slate-400" />
                        {formatDateTime(booking.event.event_datetime)}
                      </span>
                    </div>
                  )}

                  <p className="text-xs text-slate-400">
                    Booked on {formatDateTime(booking.booked_at)} • {booking.tickets} ticket(s) @ $
                    {Number(booking.unit_price).toFixed(2)} each
                  </p>
                </div>

                <div className="flex items-center justify-between gap-4 sm:flex-col sm:items-end">
                  <div className="text-left sm:text-right">
                    <span className="text-xs text-slate-400">Total Paid</span>
                    <p className="text-xl font-bold text-slate-900">
                      ${Number(booking.total_price).toFixed(2)}
                    </p>
                  </div>

                  {canCancel && (
                    <button
                      type="button"
                      disabled={cancellingId === booking.id}
                      onClick={() => handleCancel(booking.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-sm font-semibold text-red-700 transition hover:bg-red-100 disabled:opacity-60"
                    >
                      <XCircle className="h-4 w-4" />
                      {cancellingId === booking.id ? "Cancelling..." : "Cancel"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
