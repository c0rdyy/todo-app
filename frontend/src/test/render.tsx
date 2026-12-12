import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router'

import { App } from '../App'
import { createQueryClient } from '../lib/queryClient'

/** Показывает текущий путь и параметры, чтобы тесты проверяли переходы. */
function LocationProbe() {
  const location = useLocation()
  return (
    <>
      <output data-testid="location">{location.pathname}</output>
      <output data-testid="search">{location.search}</output>
    </>
  )
}

/** Отрисовать всё приложение с чистым кэшем на заданном адресе. */
export function renderApp(route = '/') {
  const queryClient = createQueryClient()
  const user = userEvent.setup()
  const result = render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[route]}>
        <App />
        <LocationProbe />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { ...result, user, queryClient }
}
