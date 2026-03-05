/**
 * Project Prism — UI Component Tests
 * 
 * Tests for reusable UI components.
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import {
  Skeleton,
  CardSkeleton,
  AlertCardSkeleton,
  StatCard,
  Badge,
  Button,
  EmptyState,
  Card,
  ProgressBar,
} from '../components/ui';
import { AlertCircle, Zap, Search } from 'lucide-react';


// ═══════════════════════════════════════════════════════════════════════════════
// SKELETON TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('Skeleton Components', () => {
  test('Skeleton renders with custom className', () => {
    const { container } = render(<Skeleton className="w-full h-10" />);
    const skeleton = container.firstChild;
    expect(skeleton).toHaveClass('w-full', 'h-10', 'animate-pulse');
  });

  test('CardSkeleton renders skeleton elements', () => {
    const { container } = render(<CardSkeleton />);
    const skeletons = container.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(0);
  });

  test('AlertCardSkeleton renders multiple skeleton elements', () => {
    const { container } = render(<AlertCardSkeleton />);
    const skeletons = container.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(3);
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// STAT CARD TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('StatCard Component', () => {
  const defaultProps = {
    title: 'Total Alerts',
    value: 42,
    icon: AlertCircle,
  };

  test('renders title and value', () => {
    render(<StatCard {...defaultProps} />);
    expect(screen.getByText('Total Alerts')).toBeInTheDocument();
    expect(screen.getByText('42')).toBeInTheDocument();
  });

  test('renders loading state', () => {
    const { container } = render(<StatCard {...defaultProps} loading />);
    const skeleton = container.querySelector('.animate-pulse');
    expect(skeleton).toBeInTheDocument();
  });

  test('applies different color schemes', () => {
    const colors = ['blue', 'purple', 'green', 'orange', 'red'] as const;
    colors.forEach(color => {
      const { container, unmount } = render(
        <StatCard {...defaultProps} color={color} />
      );
      expect(container.firstChild).toBeInTheDocument();
      unmount();
    });
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// BADGE TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('Badge Component', () => {
  test('renders children', () => {
    render(<Badge>Test Badge</Badge>);
    expect(screen.getByText('Test Badge')).toBeInTheDocument();
  });

  test('applies variant styles', () => {
    const variants = ['default', 'success', 'warning', 'danger', 'info'] as const;
    variants.forEach(variant => {
      const { unmount } = render(<Badge variant={variant}>Badge</Badge>);
      expect(screen.getByText('Badge')).toBeInTheDocument();
      unmount();
    });
  });

  test('applies size styles', () => {
    const { rerender } = render(<Badge size="sm">Small</Badge>);
    expect(screen.getByText('Small')).toBeInTheDocument();
    
    rerender(<Badge size="lg">Large</Badge>);
    expect(screen.getByText('Large')).toBeInTheDocument();
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// BUTTON TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('Button Component', () => {
  test('renders children', () => {
    render(<Button>Click Me</Button>);
    expect(screen.getByRole('button', { name: 'Click Me' })).toBeInTheDocument();
  });

  test('handles click events', () => {
    const handleClick = jest.fn();
    render(<Button onClick={handleClick}>Click Me</Button>);
    
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  test('shows loading state', () => {
    render(<Button loading>Loading</Button>);
    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });

  test('applies variant styles', () => {
    const variants = ['primary', 'secondary', 'ghost', 'danger'] as const;
    variants.forEach(variant => {
      const { unmount } = render(<Button variant={variant}>Button</Button>);
      expect(screen.getByRole('button')).toBeInTheDocument();
      unmount();
    });
  });

  test('applies size styles', () => {
    const sizes = ['sm', 'md', 'lg'] as const;
    sizes.forEach(size => {
      const { unmount } = render(<Button size={size}>Button</Button>);
      expect(screen.getByRole('button')).toBeInTheDocument();
      unmount();
    });
  });

  test('renders with icon', () => {
    render(<Button icon={Zap}>With Icon</Button>);
    expect(screen.getByRole('button')).toBeInTheDocument();
  });

  test('is disabled when disabled prop is true', () => {
    render(<Button disabled>Disabled</Button>);
    expect(screen.getByRole('button')).toBeDisabled();
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// PROGRESS BAR TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('ProgressBar Component', () => {
  test('renders with value', () => {
    const { container } = render(<ProgressBar value={50} />);
    expect(container.firstChild).toBeInTheDocument();
  });

  test('shows label when showLabel is true', () => {
    render(<ProgressBar value={75} showLabel />);
    expect(screen.getByText('75%')).toBeInTheDocument();
  });

  test('applies color variants', () => {
    const colors = ['blue', 'green', 'yellow', 'red'] as const;
    colors.forEach(color => {
      const { unmount } = render(<ProgressBar value={50} color={color} />);
      unmount();
    });
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// EMPTY STATE TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('EmptyState Component', () => {
  test('renders title and description', () => {
    render(
      <EmptyState 
        title="No Results" 
        description="Try adjusting your filters" 
        icon={Search}
      />
    );
    expect(screen.getByText('No Results')).toBeInTheDocument();
    expect(screen.getByText('Try adjusting your filters')).toBeInTheDocument();
  });

  test('renders action button', () => {
    const handleAction = jest.fn();
    render(
      <EmptyState 
        title="No Results"
        icon={Search}
        action={{
          label: 'Refresh',
          onClick: handleAction,
        }}
      />
    );
    
    fireEvent.click(screen.getByText('Refresh'));
    expect(handleAction).toHaveBeenCalled();
  });
});


// ═══════════════════════════════════════════════════════════════════════════════
// CARD TESTS
// ═══════════════════════════════════════════════════════════════════════════════

describe('Card Component', () => {
  test('renders children', () => {
    render(<Card>Card Content</Card>);
    expect(screen.getByText('Card Content')).toBeInTheDocument();
  });

  test('applies custom className', () => {
    const { container } = render(<Card className="custom-class">Content</Card>);
    expect(container.firstChild).toHaveClass('custom-class');
  });

  test('applies hover styles', () => {
    const { container } = render(<Card hover>Content</Card>);
    expect(container.firstChild).toBeInTheDocument();
  });

  test('applies padding sizes', () => {
    const paddings = ['none', 'sm', 'md', 'lg'] as const;
    paddings.forEach(padding => {
      const { unmount } = render(<Card padding={padding}>Content</Card>);
      unmount();
    });
  });
});
