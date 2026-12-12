import { screen } from '@testing-library/react'

import { apiError, installFakeApi, json, noContent } from '../../test/fakeApi'
import { renderApp } from '../../test/render'

const user = { id: 1, email: 'artem@example.com', created_at: '2026-12-12T13:00:00Z' }
const notLoggedIn = () => apiError(401, 'not_authenticated', 'Требуется вход в систему')

function location() {
  return screen.getByTestId('location').textContent
}

describe('защита маршрутов', () => {
  it('гостя с главной отправляет на вход', async () => {
    installFakeApi({ 'GET /auth/me': notLoggedIn })

    renderApp('/')

    expect(await screen.findByRole('heading', { name: 'Вход' })).toBeInTheDocument()
    expect(location()).toBe('/login')
  })

  it('вошедшему показывает задачи и email в шапке', async () => {
    installFakeApi({ 'GET /auth/me': () => json(200, user) })

    renderApp('/')

    expect(await screen.findByText('artem@example.com')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Выйти' })).toBeInTheDocument()
  })

  it('вошедшего со страницы входа ведёт к задачам', async () => {
    installFakeApi({ 'GET /auth/me': () => json(200, user) })

    renderApp('/login')

    expect(await screen.findByRole('button', { name: 'Выйти' })).toBeInTheDocument()
    expect(location()).toBe('/')
  })

  it('сообщает, если сервер недоступен', async () => {
    installFakeApi({ 'GET /auth/me': () => new Response('', { status: 503 }) })

    renderApp('/')

    expect(await screen.findByText(/Не удалось связаться с сервером/, {}, { timeout: 5000 })).toBeInTheDocument()
  })
})

describe('вход', () => {
  it('показывает ошибку сервера при неверном пароле', async () => {
    const { calls } = installFakeApi({
      'GET /auth/me': notLoggedIn,
      'POST /auth/login': () => apiError(401, 'invalid_credentials', 'Неверный email или пароль'),
    })
    const { user: actor } = renderApp('/login')

    await actor.type(await screen.findByLabelText('Email'), 'artem@example.com')
    await actor.type(screen.getByLabelText('Пароль'), 'wrong-password')
    await actor.click(screen.getByRole('button', { name: 'Войти' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Неверный email или пароль')
    expect(location()).toBe('/login')
    expect(calls.at(-1)).toEqual({
      method: 'POST',
      path: '/auth/login',
      body: { email: 'artem@example.com', password: 'wrong-password' },
    })
  })

  it('после успешного входа открывает задачи', async () => {
    installFakeApi({
      'GET /auth/me': notLoggedIn,
      'POST /auth/login': () => json(200, user),
    })
    const { user: actor } = renderApp('/login')

    await actor.type(await screen.findByLabelText('Email'), '  artem@example.com ')
    await actor.type(screen.getByLabelText('Пароль'), 'correct-password')
    await actor.click(screen.getByRole('button', { name: 'Войти' }))

    expect(await screen.findByRole('button', { name: 'Выйти' })).toBeInTheDocument()
    expect(location()).toBe('/')
  })

  it('не отправляет форму с пустыми полями', async () => {
    const { calls } = installFakeApi({ 'GET /auth/me': notLoggedIn })
    const { user: actor } = renderApp('/login')

    await actor.click(await screen.findByRole('button', { name: 'Войти' }))

    expect(screen.getByText(/Введите email/)).toBeInTheDocument()
    expect(screen.getByText('Введите пароль')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true')
    expect(calls.map((call) => call.path)).toEqual(['/auth/me'])
  })
})

describe('регистрация', () => {
  it('проверяет длину пароля до запроса', async () => {
    const { calls } = installFakeApi({ 'GET /auth/me': notLoggedIn })
    const { user: actor } = renderApp('/register')

    await actor.type(await screen.findByLabelText('Email'), 'artem@example.com')
    await actor.type(screen.getByLabelText('Пароль'), 'short')
    await actor.click(screen.getByRole('button', { name: 'Создать аккаунт' }))

    expect(screen.getByText('Пароль должен быть не короче 8 символов')).toBeInTheDocument()
    expect(calls).toHaveLength(1)
  })

  it('показывает, что email занят', async () => {
    installFakeApi({
      'GET /auth/me': notLoggedIn,
      'POST /auth/register': () =>
        apiError(409, 'email_already_registered', 'Такой email уже зарегистрирован'),
    })
    const { user: actor } = renderApp('/register')

    await actor.type(await screen.findByLabelText('Email'), 'artem@example.com')
    await actor.type(screen.getByLabelText('Пароль'), 'correct-password')
    await actor.click(screen.getByRole('button', { name: 'Создать аккаунт' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Такой email уже зарегистрирован')
  })

  it('после регистрации сразу открывает задачи', async () => {
    installFakeApi({
      'GET /auth/me': notLoggedIn,
      'POST /auth/register': () => json(201, user),
    })
    const { user: actor } = renderApp('/register')

    await actor.type(await screen.findByLabelText('Email'), 'artem@example.com')
    await actor.type(screen.getByLabelText('Пароль'), 'correct-password')
    await actor.click(screen.getByRole('button', { name: 'Создать аккаунт' }))

    expect(await screen.findByText('artem@example.com')).toBeInTheDocument()
  })

  it('со страницы входа можно перейти к регистрации', async () => {
    installFakeApi({ 'GET /auth/me': notLoggedIn })
    const { user: actor } = renderApp('/login')

    await actor.click(await screen.findByRole('link', { name: 'Зарегистрироваться' }))

    expect(screen.getByRole('heading', { name: 'Регистрация' })).toBeInTheDocument()
  })
})

describe('выход', () => {
  it('закрывает сессию и возвращает на вход', async () => {
    const { calls } = installFakeApi({
      'GET /auth/me': () => json(200, user),
      'POST /auth/logout': noContent,
    })
    const { user: actor, queryClient } = renderApp('/')

    await actor.click(await screen.findByRole('button', { name: 'Выйти' }))

    expect(await screen.findByRole('heading', { name: 'Вход' })).toBeInTheDocument()
    expect(calls.some((call) => call.path === '/auth/logout')).toBe(true)
    expect(queryClient.getQueryData(['auth', 'me'])).toBeNull()
  })
})
