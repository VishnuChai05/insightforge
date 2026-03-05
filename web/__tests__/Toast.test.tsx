/**
 * Project Prism — Toast Component Tests
 * 
 * Tests for Toast notification system.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { ToastProvider, useToast } from '../components/Toast';


// Test component to access toast context
function ToastTester() {
  const { addToast, removeToast, toasts } = useToast();
  
  return (
    <div>
      <button onClick={() => addToast({ type: 'success', title: 'Success', message: 'Success message' })}>
        Show Success
      </button>
      <button onClick={() => addToast({ type: 'error', title: 'Error', message: 'Error message' })}>
        Show Error
      </button>
      <button onClick={() => addToast({ type: 'warning', title: 'Warning', message: 'Warning message' })}>
        Show Warning
      </button>
      <button onClick={() => addToast({ type: 'info', title: 'Info', message: 'Info message' })}>
        Show Info
      </button>
      <span data-testid="toast-count">{toasts.length}</span>
    </div>
  );
}


describe('ToastProvider', () => {
  test('renders children', () => {
    render(
      <ToastProvider>
        <div>Test Child</div>
      </ToastProvider>
    );
    expect(screen.getByText('Test Child')).toBeInTheDocument();
  });

  test('throws when useToast is used outside provider', () => {
    // Suppress console.error for this test
    const spy = jest.spyOn(console, 'error').mockImplementation(() => {});
    
    function BadComponent() {
      useToast();
      return null;
    }
    
    expect(() => render(<BadComponent />)).toThrow('useToast must be used within a ToastProvider');
    spy.mockRestore();
  });
});


describe('Toast Functionality', () => {
  test('adds success toast', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Success'));
    
    await waitFor(() => {
      expect(screen.getByText('Success')).toBeInTheDocument();
      expect(screen.getByText('Success message')).toBeInTheDocument();
    });
  });

  test('adds error toast', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Error'));
    
    await waitFor(() => {
      expect(screen.getByText('Error')).toBeInTheDocument();
    });
  });

  test('adds warning toast', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Warning'));
    
    await waitFor(() => {
      expect(screen.getByText('Warning')).toBeInTheDocument();
    });
  });

  test('adds info toast', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Info'));
    
    await waitFor(() => {
      expect(screen.getByText('Info')).toBeInTheDocument();
    });
  });

  test('dismisses toast when close button clicked', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Success'));
    
    await waitFor(() => {
      expect(screen.getByText('Success')).toBeInTheDocument();
    });
    
    // Click dismiss button
    const dismissButton = screen.getByRole('button', { name: /dismiss/i });
    fireEvent.click(dismissButton);
    
    await waitFor(() => {
      expect(screen.queryByText('Success')).not.toBeInTheDocument();
    });
  });

  test('shows multiple toasts', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Success'));
    fireEvent.click(screen.getByText('Show Error'));
    
    await waitFor(() => {
      expect(screen.getByText('Success')).toBeInTheDocument();
      expect(screen.getByText('Error')).toBeInTheDocument();
    });
  });

  test('toasts have role="alert" for accessibility', async () => {
    render(
      <ToastProvider>
        <ToastTester />
      </ToastProvider>
    );
    
    fireEvent.click(screen.getByText('Show Info'));
    
    await waitFor(() => {
      const alerts = screen.getAllByRole('alert');
      expect(alerts.length).toBeGreaterThan(0);
    });
  });
});
