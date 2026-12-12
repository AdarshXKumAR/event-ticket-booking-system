import { useEffect, useState } from "react";
import {
  Calendar,
  MapPin,
  Pencil,
  Plus,
  Search,
  Ticket,
  Trash2,
  Users,
} from "lucide-react";
import { bookingsApi, eventsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import AddSeatsModal from "../components/AddSeatsModal";
import BookModal from "../components/BookModal";
import EventFormModal from "../components/EventFormModal";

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

export default function EventsDashboardPage() {
  const { isAdmin } = useAuth();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: "", message: "" });

  const [filters, setFilters] = useState({
    name: "",
    venue: "",
    category: "",
    start_date: "",
    end_date: "",
    min_price: "",
    max_price: "",
  });

  const [bookingEvent, setBookingEvent] = useState(null);
  const [editingEvent, setEditingEvent] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [seatsEvent, setSeatsEvent] = useState(null);

  const loadEvents = async () => {
    setLoading(true);
    try {
      const data = await eventsApi.listUpcoming();
      setEvents(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message || "Failed to load events" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEvents();
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setBanner({ type: "", message: "" });
    try {
      const payload = {
        ...filters,
        start_date: filters.start_date ? new Date(filters.start_date).toISOString() : "",
        end_date: filters.end_date ? new Date(filters.end_date).toISOString() : "",
      };
      const data = await eventsApi.search(payload);
      setEvents(data);
    } catch (err) {
      setBanner({ type: "error", message: err.message || "Search failed" });
    } finally {
      setLoading(false);
    }
  };

  const handleResetFilters = () => {
    setFilters({
      name: "",
      venue: "",
      category: "",
      start_date: "",
      end_date: "",
      min_price: "",
      max_price: "",
    });
    setBanner({ type: "", message: "" });
    loadEvents();
  };

  const handleBookConfirm = async (eventId, tickets) => {
    const res = await bookingsApi.book(eventId, tickets);
    setBanner({
      type: "success",
      message: `Booked ${res.tickets} ticket(s) for $${Number(res.total_price).toFixed(2)}!`,
    });
    await loadEvents();
  };

  const handleCreateEvent = async (payload) => {
    await eventsApi.create(payload);
    setBanner({ type: "success", message: "Event created successfully." });
    await loadEvents();
  };

  const handleUpdateEvent = async (payload) => {
    await eventsApi.update(editingEvent.id, payload);
    setBanner({ type: "success", message: "Event updated successfully." });
    await loadEvents();
  };

  const handleDeleteEvent = async (event) => {
    setBanner({ type: "", message: "" });
    try {
      await eventsApi.remove(event.id);
      setBanner({ type: "success", message: `Deleted "${event.name}".` });
      await loadEvents();
    } catch (err) {
      setBanner({ type: "error", message: err.message || "Failed to delete event" });
    }
  };

  const handleAddSeatsConfirm = async (eventId, seats) => {
    const updated = await eventsApi.addSeats(eventId, seats);
    setBanner({
      type: "success",
      message: `Added ${seats} seat(s). Available seats: ${updated.available_seats}.`,
    });
    await loadEvents();
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
          <p className="mt-1 text-sm text-slate-500">
            Discover concerts, conferences, sports, and theatre near you.
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            Add Event
          </button>
        )}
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

      {/* Search & Filters */}
      <form
        onSubmit={handleSearch}
        className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <input
            type="text"
            placeholder="Event name..."
            value={filters.name}
            onChange={(e) => setFilters((p) => ({ ...p, name: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
          <input
            type="text"
            placeholder="Venue..."
            value={filters.venue}
            onChange={(e) => setFilters((p) => ({ ...p, venue: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
          <select
            value={filters.category}
            onChange={(e) => setFilters((p) => ({ ...p, category: e.target.value }))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Categories</option>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
            <option value="workshop">Workshop</option>
          </select>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              min="0"
              step="0.01"
              placeholder="Min $"
              value={filters.min_price}
              onChange={(e) => setFilters((p) => ({ ...p, min_price: e.target.value }))}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
            <input
              type="number"
              min="0"
              step="0.01"
              placeholder="Max $"
              value={filters.max_price}
              onChange={(e) => setFilters((p) => ({ ...p, max_price: e.target.value }))}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-500">From Date</label>
            <input
              type="datetime-local"
              value={filters.start_date}
              onChange={(e) => setFilters((p) => ({ ...p, start_date: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-500">To Date</label>
            <input
              type="datetime-local"
              value={filters.end_date}
              onChange={(e) => setFilters((p) => ({ ...p, end_date: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="flex items-end gap-2 sm:col-span-2">
            <button
              type="submit"
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              <Search className="h-4 w-4" />
              Search
            </button>
            <button
              type="button"
              onClick={handleResetFilters}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Reset
            </button>
          </div>
        </div>
      </form>

      {/* Events Grid */}
      {loading ? (
        <div className="mt-10 text-center text-sm text-slate-500">Loading events...</div>
      ) : events.length === 0 ? (
        <div className="mt-10 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-base font-semibold text-slate-700">No upcoming events found</p>
          <p className="mt-1 text-sm text-slate-500">
            Try clearing your search filters or check back later.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => {
            const isPast = parseUtcDate(event.event_datetime) <= new Date();
            const isSoldOut = event.available_seats <= 0;
            const cannotBook = isPast || isSoldOut;

            return (
              <div
                key={event.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold uppercase text-indigo-700">
                      {event.category}
                    </span>
                    <span className="font-mono text-xs text-slate-400">{event.event_code}</span>
                  </div>

                  <h3 className="mt-3 text-lg font-bold text-slate-900">{event.name}</h3>

                  <div className="mt-3 space-y-2 text-sm text-slate-600">
                    <div className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 text-slate-400" />
                      <span>{event.venue}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Calendar className="h-4 w-4 text-slate-400" />
                      <span>{formatDateTime(event.event_datetime)}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Users className="h-4 w-4 text-slate-400" />
                      <span>
                        {isSoldOut ? (
                          <span className="font-semibold text-red-600">Sold Out</span>
                        ) : (
                          `${event.available_seats} seats available`
                        )}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="mt-6 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Ticket Price</span>
                      <p className="text-xl font-bold text-slate-900">
                        ${Number(event.ticket_price).toFixed(2)}
                      </p>
                    </div>

                    <button
                      type="button"
                      disabled={cannotBook}
                      onClick={() => setBookingEvent(event)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
                    >
                      <Ticket className="h-4 w-4" />
                      {isPast ? "Started" : isSoldOut ? "Sold Out" : "Book"}
                    </button>
                  </div>

                  {isAdmin && (
                    <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                      <button
                        type="button"
                        onClick={() => setSeatsEvent(event)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        Add Seats
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingEvent(event)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Pencil className="h-3.5 w-3.5" />
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteEvent(event)}
                        className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Delete
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {bookingEvent && (
        <BookModal
          event={bookingEvent}
          onClose={() => setBookingEvent(null)}
          onConfirm={handleBookConfirm}
        />
      )}

      {showCreateModal && (
        <EventFormModal
          onClose={() => setShowCreateModal(false)}
          onSubmit={handleCreateEvent}
        />
      )}

      {editingEvent && (
        <EventFormModal
          initialEvent={editingEvent}
          onClose={() => setEditingEvent(null)}
          onSubmit={handleUpdateEvent}
        />
      )}

      {seatsEvent && (
        <AddSeatsModal
          event={seatsEvent}
          onClose={() => setSeatsEvent(null)}
          onConfirm={handleAddSeatsConfirm}
        />
      )}
    </div>
  );
}
