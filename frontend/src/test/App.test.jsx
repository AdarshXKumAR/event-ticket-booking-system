import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import EventsDashboardPage from "../pages/EventsDashboardPage";
import MyBookingsPage from "../pages/MyBookingsPage";
import { bookingsApi, eventsApi } from "../api/client";

vi.mock("../api/client", async () => {
  const actual = await vi.importActual("../api/client");
  return {
    ...actual,
    eventsApi: {
      listUpcoming: vi.fn(),
      search: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
      remove: vi.fn(),
      addSeats: vi.fn(),
    },
    bookingsApi: {
      book: vi.fn(),
      myBookings: vi.fn(),
      cancel: vi.fn(),
    },
  };
});

function setLoggedInUser(user) {
  localStorage.setItem("auth_token", "fake-jwt");
  localStorage.setItem("auth_user", JSON.stringify(user));
}

describe("EventsDashboardPage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("disables Book button when event is sold out or already started and hides Admin controls for USER", async () => {
    setLoggedInUser({ id: 1, name: "User", email: "u@test.com", role: "USER" });
    const futureIso = new Date(Date.now() + 86400000).toISOString();
    const pastIso = new Date(Date.now() - 86400000).toISOString();

    eventsApi.listUpcoming.mockResolvedValue([
      {
        id: 1,
        event_code: "OPEN-1",
        name: "Open Concert",
        venue: "Hall A",
        category: "concert",
        event_datetime: futureIso,
        ticket_price: "50.00",
        available_seats: 10,
      },
      {
        id: 2,
        event_code: "SOLD-1",
        name: "Sold Out Show",
        venue: "Hall B",
        category: "theatre",
        event_datetime: futureIso,
        ticket_price: "75.00",
        available_seats: 0,
      },
      {
        id: 3,
        event_code: "PAST-1",
        name: "Started Show",
        venue: "Hall C",
        category: "sports",
        event_datetime: pastIso,
        ticket_price: "25.00",
        available_seats: 5,
      },
    ]);

    render(
      <MemoryRouter>
        <AuthProvider>
          <EventsDashboardPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Open Concert")).toBeInTheDocument());

    expect(screen.getByRole("button", { name: /^Book$/i })).toBeEnabled();
    expect(screen.getByRole("button", { name: /Sold Out/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Started/i })).toBeDisabled();
    expect(screen.queryByRole("button", { name: /Add Event/i })).not.toBeInTheDocument();
  });

  it("shows Admin management controls for ADMIN users", async () => {
    setLoggedInUser({ id: 2, name: "Admin", email: "a@test.com", role: "ADMIN" });
    const futureIso = new Date(Date.now() + 86400000).toISOString();

    eventsApi.listUpcoming.mockResolvedValue([
      {
        id: 1,
        event_code: "ADM-1",
        name: "Admin Event",
        venue: "Main Hall",
        category: "conference",
        event_datetime: futureIso,
        ticket_price: "100.00",
        available_seats: 20,
      },
    ]);

    render(
      <MemoryRouter>
        <AuthProvider>
          <EventsDashboardPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Admin Event")).toBeInTheDocument());
    expect(screen.getByRole("button", { name: /Add Event/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Add Seats/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Edit/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Delete/i })).toBeInTheDocument();
  });
});

describe("MyBookingsPage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("shows Cancel button only for CONFIRMED upcoming bookings", async () => {
    setLoggedInUser({ id: 1, name: "User", email: "u@test.com", role: "USER" });
    const futureIso = new Date(Date.now() + 86400000).toISOString();

    bookingsApi.myBookings.mockResolvedValue([
      {
        id: 10,
        event_id: 1,
        tickets: 2,
        unit_price: "50.00",
        total_price: "100.00",
        booked_at: new Date().toISOString(),
        status: "CONFIRMED",
        event: {
          id: 1,
          event_code: "EVT-1",
          name: "Future Concert",
          venue: "Arena",
          category: "concert",
          event_datetime: futureIso,
          ticket_price: "50.00",
        },
      },
      {
        id: 11,
        event_id: 2,
        tickets: 1,
        unit_price: "30.00",
        total_price: "30.00",
        booked_at: new Date().toISOString(),
        status: "CANCELLED",
        event: {
          id: 2,
          event_code: "EVT-2",
          name: "Cancelled Play",
          venue: "Stage",
          category: "theatre",
          event_datetime: futureIso,
          ticket_price: "30.00",
        },
      },
    ]);

    render(
      <MemoryRouter>
        <AuthProvider>
          <MyBookingsPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Future Concert")).toBeInTheDocument());
    expect(screen.getByText("Cancelled Play")).toBeInTheDocument();

    const cancelButtons = screen.getAllByRole("button", { name: /^Cancel$/i });
    expect(cancelButtons).toHaveLength(1);
  });
});
