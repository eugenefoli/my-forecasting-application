/**
 * Tests for ModelCompareTable component.
 */

import { render, screen, fireEvent } from "@testing-library/react";
import { ModelCompareTable } from "@/components/charts/ModelCompareTable";

const mockCvResults = [
  { name: "AutoARIMA", cv_metrics: { mape: 5.2, mae: 3.1, rmse: 4.0 }, error: null },
  { name: "Naive", cv_metrics: { mape: 9.8, mae: 6.2, rmse: 7.5 }, error: null },
  { name: "LightGBM", cv_metrics: { mape: 4.1, mae: 2.9, rmse: 3.8 }, error: null },
];

describe("ModelCompareTable", () => {
  it("renders all model names", () => {
    render(<ModelCompareTable cvResults={mockCvResults} />);
    expect(screen.getByText("AutoARIMA")).toBeInTheDocument();
    expect(screen.getByText("Naive")).toBeInTheDocument();
    expect(screen.getByText("LightGBM")).toBeInTheDocument();
  });

  it("marks the best model (lowest MAPE)", () => {
    render(<ModelCompareTable cvResults={mockCvResults} />);
    expect(screen.getByText("★ Best")).toBeInTheDocument();
    // LightGBM has lowest MAPE (4.1), should be first
    const rows = screen.getAllByRole("row");
    expect(rows[1].textContent).toContain("LightGBM");
  });

  it("shows MAPE values formatted to 2 decimal places", () => {
    render(<ModelCompareTable cvResults={mockCvResults} />);
    expect(screen.getByText("5.20%")).toBeInTheDocument();
    expect(screen.getByText("9.80%")).toBeInTheDocument();
  });

  it("re-sorts on clicking MAE header", () => {
    render(<ModelCompareTable cvResults={mockCvResults} />);
    fireEvent.click(screen.getByText(/MAE/));
    const rows = screen.getAllByRole("row");
    // LightGBM has lowest MAE (2.9)
    expect(rows[1].textContent).toContain("LightGBM");
  });

  it("returns null when no cv results", () => {
    const { container } = render(<ModelCompareTable cvResults={[]} />);
    expect(container.firstChild).toBeNull();
  });
});
