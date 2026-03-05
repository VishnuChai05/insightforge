/**
 * Project Prism — Layout Component Tests
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import Layout from '../components/Layout';


describe('Layout Component', () => {
  test('renders children', () => {
    render(
      <Layout>
        <div data-testid="child">Child Content</div>
      </Layout>
    );
    expect(screen.getByTestId('child')).toBeInTheDocument();
    expect(screen.getByText('Child Content')).toBeInTheDocument();
  });

  test('renders navigation', () => {
    render(<Layout><div /></Layout>);
    const nav = screen.getByRole('navigation');
    expect(nav).toBeInTheDocument();
  });

  test('renders logo/brand name', () => {
    render(<Layout><div /></Layout>);
    // Should have Project Prism branding
    expect(screen.getAllByText(/prism/i).length).toBeGreaterThan(0);
  });

  test('renders navigation links', () => {
    render(<Layout><div /></Layout>);
    
    // Should have main navigation items
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);
  });

  test('navigation links are accessible', () => {
    render(<Layout><div /></Layout>);
    
    const links = screen.getAllByRole('link');
    links.forEach(link => {
      expect(link).toHaveAttribute('href');
    });
  });

  test('renders main content area', () => {
    render(<Layout><main data-testid="content">Content</main></Layout>);
    expect(screen.getByTestId('content')).toBeInTheDocument();
  });

  test('has proper semantic structure', () => {
    const { container } = render(<Layout><div /></Layout>);
    
    // Should have semantic elements
    expect(container.querySelector('nav, header')).toBeInTheDocument();
  });
});
