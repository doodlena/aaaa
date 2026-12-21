import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ResourceDetail } from '../api/types';
import i18n from '../i18n';
import { ResourcePage } from '../pages/ResourcePage';
import { mockFetch, renderApp, summary } from '../test/utils';

function detail(overrides: Partial<ResourceDetail> = {}): ResourceDetail {
  return {
    ...summary({
      id: 5,
      name: '[TEST] Birch Hill Church Pantry',
      website: null,
      eligibility: {
        photo_id: 'unknown',
        proof_of_address: 'unknown',
        income_documentation: 'unknown',
        appointment: 'unknown',
        residency: 'required',
        referral: 'unknown',
        registration: 'unknown',
        student_affiliation: 'unknown',
      },
    }),
    organization: { name: '[TEST] Birch Hill Church', public_name: null, website: null, phone: null, description: 'We share food every week.', description_lang: 'en' },
    location_website: null,
    email: null,
    registration_url: null,
    accessibility: { wheelchair_accessible: 'unknown', notes: null, parking: null, transit: null, entrance: null },
    notes: null,
    notes_lang: null,
    services: [
      {
        id: 12, service_type: 'pantry_pickup', description: 'Groceries on Saturdays.', description_lang: 'en', offering_status: 'regular', frequency: null,
        appointment_required: 'unknown', registration_required: 'unknown', household_limit: null, visit_limit: null, notes: null,
        food_types: ['general_groceries'], last_verified_at: null,
      },
    ],
    eligibility_details: [
      { requirement_type: 'residency', status: 'required', details: 'Fairfax County residents', values: {}, scope: 'location', service_id: null, verified_at: null },
    ],
    schedules: {
      distribution: [{ weekday: 5, opens: '09:00', closes: '11:00', week_of_month: -1, valid_from: null, valid_to: null, appointment_only: false, notes: null, service_id: 12 }],
      operating_hours: [],
    },
    upcoming_windows: [],
    exceptions: [],
    events: [],
    current_inventory: null,
    sources: [{ source_id: 'synthetic-fixtures', name: 'Synthetic fixtures', url: 'https://example.org/syn', last_seen_at: '2026-10-01T00:00:00Z', is_synthetic: true }],
    translations: {
      'service:12:description': { text: 'Comestibles los sábados.', is_machine: true, reviewed: false },
    },
    directions: {
      osm: 'https://www.openstreetmap.org/directions?route=%3B38.86%2C-77.099',
      apple: 'https://maps.apple.com/?daddr=38.86,-77.099',
      google: 'https://www.google.com/maps/dir/?api=1&destination=38.86,-77.099',
      geo: 'geo:38.86,-77.099',
    },
    ...overrides,
  };
}

describe('Resource detail', () => {
  it('Directions opens Apple Maps on Apple devices', async () => {
    const ua = vi.spyOn(navigator, 'userAgent', 'get').mockReturnValue('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)');
    try {
      mockFetch([{ path: '/api/resources/5', body: detail() }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
      renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
      expect(await screen.findByTestId('directions')).toHaveAttribute('href', expect.stringContaining('maps.apple.com'));
      expect(screen.getByRole('link', { name: 'Google Maps' })).toBeInTheDocument();
    } finally {
      ua.mockRestore();
    }
  });

  it('lists only stated requirements: unknown ones are left out, never shown as not required', async () => {
    mockFetch([{ path: '/api/resources/5', body: detail() }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    const table = await screen.findByRole('table', { name: 'Requirements and their status' });
    expect(within(table).queryByRole('row', { name: /Photo ID/ })).toBeNull();
    expect(table.querySelector('.tri--unknown')).toBeNull();
    const residency = within(table).getByRole('row', { name: /Must live in a certain area/ });
    expect(residency).toHaveTextContent('Required');
    expect(residency).toHaveTextContent('Fairfax County residents');
    expect(within(table).queryByText(/Not required/)).toBeNull();
  });

  it('leaves unknown service rules and access facts out instead of showing "Ask"', async () => {
    mockFetch([{ path: '/api/resources/5', body: detail({ languages: [] }) }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: ['bags', 'call_ahead'], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    const svc = (await screen.findByText('Groceries on Saturdays.')).closest('.service') as HTMLElement;
    expect(within(svc).queryByText('Appointment')).toBeNull();
    expect(within(svc).queryByText('Ask')).toBeNull();
    // wheelchair, entrance, parking, transit and languages all unknown → no access section at all
    expect(screen.queryByRole('heading', { name: 'Getting there and access' })).toBeNull();
    expect(screen.queryByText(/items marked/)).toBeNull();
    // no office hours stated → no empty "Office hours" block
    expect(screen.queryByRole('heading', { name: 'Office hours' })).toBeNull();
  });

  it('asks people to check what to bring when no requirement is stated', async () => {
    const d = detail();
    mockFetch([{ path: '/api/resources/5', body: { ...d, eligibility: Object.fromEntries(Object.keys(d.eligibility).map((k) => [k, 'unknown'])), eligibility_details: [] } },
               { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    expect(await screen.findByText('Ask what to bring when you call.')).toBeInTheDocument();
    expect(screen.queryByRole('table', { name: 'Requirements and their status' })).toBeNull();
    expect(screen.queryByText(/Not required/)).toBeNull();
  });

  it('shows directions, sources, unknown website, caveats, schedule rules and the test-data badge', async () => {
    mockFetch([{ path: '/api/resources/5', body: detail() }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    // Not an Apple device in the test browser: Directions opens Google Maps; Apple Maps and OpenStreetMap stay one tap away
    const dir = await screen.findByTestId('directions');
    expect(dir).toHaveAttribute('href', expect.stringContaining('google.com/maps/dir'));
    expect(screen.getByRole('link', { name: 'Apple Maps' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'OpenStreetMap' })).toHaveAttribute('href', expect.stringContaining('openstreetmap.org/directions'));
    // no website, no phone → those rows are left out, not shown as unknown
    expect(screen.queryByText('Official website not known')).toBeNull();
    expect(screen.queryByText('Ask the provider')).toBeNull();
    expect(screen.getByRole('link', { name: /Synthetic fixtures/ })).toHaveAttribute('href', 'https://example.org/syn');
    expect(screen.getByText('Food selection may vary.')).toBeInTheDocument();
    expect(screen.getByText('Current stock has not been confirmed.')).toBeInTheDocument();
    expect(screen.getByText('Last Saturday of the month')).toBeInTheDocument();
    expect(screen.getAllByTestId('synthetic-badge').length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: /Sign in to save/ })).toHaveAttribute('href', '/login?next=%2Fresource%2F5');
  });

  it('labels machine translations and can show the original', async () => {
    await i18n.changeLanguage('es');
    const { calls } = mockFetch([{ path: '/api/resources/5', body: detail() }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    expect(await screen.findByText('Comestibles los sábados.')).toBeInTheDocument();
    expect(screen.getByText('Traducción automática — sin revisar')).toBeInTheDocument();
    expect(calls.find((c) => c.url.pathname === '/api/resources/5')!.url.searchParams.get('lang')).toBe('es');
    expect(screen.getByRole('heading', { name: 'Quién puede recibir ayuda' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Horario' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Ver texto original' }));
    expect(screen.getByText('Groceries on Saturdays.')).toBeInTheDocument();
  });

  it('shows a not-found error from the API', async () => {
    mockFetch([{ path: '/api/resources/5', status: 404, body: { detail: 'Resource not found' } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    expect(await screen.findByRole('alert')).toHaveTextContent('could not find this listing');
  });
});

describe('where the information comes from', () => {
  it('names the source and last-checked date without calling the listing unverified', async () => {
    const body = detail({
      verification_label: 'source_reported',
      sources: [{ source_id: 'cafb', name: 'Capital Area Food Bank', url: 'https://example.org', last_seen_at: '2026-10-12T12:00:00Z', is_synthetic: false }],
    } as Partial<ResourceDetail>);
    mockFetch([{ path: '/api/resources/5', body }, { path: '/api/resources/5/visit-plan', body: { checklist: [], suggestions: [], next_windows: [] } }]);
    renderApp(<ResourcePage />, { route: '/resource/5', path: '/resource/:id' });
    const p = await screen.findByTestId('provenance');
    expect(p).toHaveTextContent('Information from Capital Area Food Bank, last checked');
    expect(p).not.toHaveTextContent('Not yet confirmed with the provider');
  });
});
