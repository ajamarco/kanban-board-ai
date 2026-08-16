import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Home from "@/app/page";

describe("Home sign-in flow", () => {
  beforeEach(() => {
    window.sessionStorage.clear();
  });

  it("shows login and blocks board by default", () => {
    render(<Home />);

    expect(screen.getByRole("heading", { name: /sign in to your board/i })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /kanban studio/i })).not.toBeInTheDocument();
  });

  it("shows an error for invalid credentials", async () => {
    render(<Home />);

    await userEvent.type(screen.getByPlaceholderText("user"), "wrong");
    await userEvent.type(screen.getByPlaceholderText("password"), "credentials");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/invalid credentials\. use user \/ password\./i);
    expect(screen.queryByRole("heading", { name: /kanban studio/i })).not.toBeInTheDocument();
  });

  it("logs in and logs out", async () => {
    render(<Home />);

    await userEvent.type(screen.getByPlaceholderText("user"), "user");
    await userEvent.type(screen.getByPlaceholderText("password"), "password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByRole("heading", { name: /kanban studio/i })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /log out/i }));

    expect(screen.getByRole("heading", { name: /sign in to your board/i })).toBeInTheDocument();
  });
});
