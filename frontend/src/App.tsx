import { BrowserRouter, Routes, Route } from "react-router-dom";
import Dashboard from "@/pages/Dashboard";
import Login from "@/pages/Login";
import PlayerPage from "@/pages/PlayerPage";
import PlayersList from "@/pages/PlayersListPage";
import Register from "@/pages/Register";
import ProtectedRoute from "@/routes/ProtectedRoute";
import MainLayout from "@/layouts/MainLayout";
import TeamsList from "@/pages/TeamsListPage";
import TeamDetails from "@/pages/TeamPage";
import GamesPage from "@/pages/GamesPage";
import GamePage from "@/pages/GamePage";
import PropsAnalysisPage from "@/pages/PropsAnalysisPage";
import RankingsPage from "@/pages/RankingsPage";
import BetHistoryPage from "@/pages/BetHistoryPage";
import PremiumPage from "@/pages/PremiumPage";
import PremiumSuccessPage from "@/pages/PremiumSuccessPage";
import AlertsPage from "@/pages/AlertsPage";
import LeaguesPage from "@/pages/LeaguesPage";
import PickRecordPage from "@/pages/PickRecordPage";

export default function AppRoutes() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <MainLayout>
                <Dashboard />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/players"
          element={
            <ProtectedRoute>
              <MainLayout>
                <PlayersList />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/player/:id"
          element={
            <ProtectedRoute>
              <MainLayout>
                <PlayerPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/teams/"
          element={
            <ProtectedRoute>
              <MainLayout>
                <TeamsList />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/teams/:id"
          element={
            <ProtectedRoute>
              <MainLayout>
                <TeamDetails />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/props-analysis"
          element={
            <ProtectedRoute>
              <MainLayout>
                <PropsAnalysisPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/props-analysis/historial"
          element={
            <ProtectedRoute>
              <MainLayout>
                <PickRecordPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/ligas"
          element={
            <ProtectedRoute>
              <MainLayout>
                <LeaguesPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/alertas"
          element={
            <ProtectedRoute>
              <MainLayout>
                <AlertsPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/rankings"
          element={
            <ProtectedRoute>
              <MainLayout>
                <RankingsPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/games"
          element={
            <ProtectedRoute>
              <MainLayout>
                <GamesPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/game/:id"
          element={
            <ProtectedRoute>
              <MainLayout>
                <GamePage />
              </MainLayout>
            </ProtectedRoute>
          }
        />


        <Route
          path="/bet-history"
          element={
            <ProtectedRoute>
              <MainLayout>
                <BetHistoryPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/premium"
          element={
            <ProtectedRoute>
              <MainLayout>
                <PremiumPage />
              </MainLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/premium/sucesso"
          element={
            <ProtectedRoute>
              <PremiumSuccessPage />
            </ProtectedRoute>
          }
        />

      </Routes>
    </BrowserRouter>
  );
}
