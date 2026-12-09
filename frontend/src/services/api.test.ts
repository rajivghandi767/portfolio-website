import { describe, test, expect, vi, beforeEach } from 'vitest';
import apiService from './api';

describe('apiService', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  test('projects.getAll returns list of projects successfully', async () => {
    const mockProjects = [
      { id: 1, title: 'Project 1', description: 'Desc 1' },
      { id: 2, title: 'Project 2', description: 'Desc 2' }
    ];

    const mockResponse = {
      ok: true,
      status: 200,
      json: () => Promise.resolve(mockProjects)
    };

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiService.projects.getAll();

    expect(fetchSpy).toHaveBeenCalled();
    expect(result.data).toEqual(mockProjects);
    expect(result.error).toBeNull();
    expect(result.status).toBe(200);
  });

  test('handles HTTP error responses gracefully', async () => {
    const mockResponse = {
      ok: false,
      status: 500,
      statusText: 'Internal Server Error',
      text: () => Promise.resolve('Database error')
    };

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiService.projects.getAll();

    expect(result.data).toBeNull();
    expect(result.error).toContain('HTTP 500: Internal Server Error - Database error');
    expect(result.status).toBe(500);
  });

  test('blog.getPreview URL-encodes slug and preview token', async () => {
    const mockResponse = {
      ok: true,
      status: 200,
      json: () => Promise.resolve({ id: 1, title: 'Draft', body: '' }),
    };
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValue(mockResponse as unknown as Response);

    await apiService.blog.getPreview('my draft', 'abc+def=123');

    const firstArg = fetchSpy.mock.calls[0]?.[0];
    expect(typeof firstArg).toBe('string');
    expect(firstArg as string).toContain('post-preview/my%20draft/?token=abc%2Bdef%3D123');
  });

  test('contact.send handles non-JSON error responses gracefully', async () => {
    const mockResponse = {
      ok: false,
      status: 502,
      statusText: 'Bad Gateway',
      json: () => Promise.reject(new SyntaxError('Unexpected token <')),
    };
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse as unknown as Response);

    const result = await apiService.contact.send({
      name: 'Rajiv',
      email: 'rajiv@example.com',
      message: 'Hello',
    });

    expect(result).toEqual({ error: 'HTTP 502: Bad Gateway' });
  });
});
