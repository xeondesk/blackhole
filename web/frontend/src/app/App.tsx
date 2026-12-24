import { Route, Routes } from "react-router-dom";

import { Layout } from "./Layout";
import { CheckPage } from "../pages/CheckPage";
import { GeneratePage } from "../pages/GeneratePage";
import { HomePage } from "../pages/HomePage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { SourcesPage } from "../pages/SourcesPage";
import { StatsPage } from "../pages/StatsPage";
import { VariantsPage } from "../pages/VariantsPage";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="generate" element={<GeneratePage />} />
        <Route path="check" element={<CheckPage />} />
        <Route path="variants" element={<VariantsPage />} />
        <Route path="sources" element={<SourcesPage />} />
        <Route path="stats" element={<StatsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
