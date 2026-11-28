import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RootLayout } from './layouts/RootLayout';
import { Dashboard } from './features/dashboard/Dashboard';
import { ArchitectureView } from './features/applications/ArchitectureView';
import { FindingsView } from './features/findings/FindingsView';
import { ChaosLabView } from './features/chaos/ChaosLabView';
import { TestWorkflowsView } from './features/tests/TestWorkflowsView';
import { ResilienceReportsView } from './features/reports/ResilienceReportsView';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 30, // 30 seconds
      refetchOnWindowFocus: false,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<RootLayout />}>
            <Route index element={<Dashboard />} />
            <Route path="applications" element={<ArchitectureView />} />
            <Route path="tests" element={<TestWorkflowsView />} />
            <Route path="experiments" element={<ChaosLabView />} />
            <Route path="findings" element={<FindingsView />} />
            <Route path="reports" element={<ResilienceReportsView />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;
