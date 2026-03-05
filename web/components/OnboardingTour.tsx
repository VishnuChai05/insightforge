'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/router';
import { 
  X, 
  ChevronRight, 
  ChevronLeft, 
  Sparkles,
  Radio,
  FileText,
  Home,
  Target,
  Settings,
  Zap,
  Download,
  HelpCircle,
  CheckCircle2,
  Moon,
  History
} from 'lucide-react';

// ══════════════════════════════════════════════════════════════════════════════
// TYPES
// ══════════════════════════════════════════════════════════════════════════════

interface TourStep {
  id: string;
  title: string;
  description: string;
  page: string;
  targetSelector?: string;
  position?: 'top' | 'bottom' | 'left' | 'right' | 'center';
  icon?: React.ReactNode;
  action?: 'navigate' | 'highlight' | 'modal';
  navigateTo?: string;
}

interface OnboardingTourProps {
  onComplete?: () => void;
  forceShow?: boolean;
}

// ══════════════════════════════════════════════════════════════════════════════
// TOUR STEPS CONFIGURATION
// ══════════════════════════════════════════════════════════════════════════════

const tourSteps: TourStep[] = [
  {
    id: 'welcome',
    title: 'Welcome to Project Prism! 🌟',
    description: 'Your AI-powered Consumer Intelligence Engine. Let me show you around and help you discover market opportunities in just a few minutes.',
    page: 'any',
    position: 'center',
    icon: <Sparkles className="h-8 w-8 text-purple-500" />,
    action: 'modal'
  },
  {
    id: 'navigation',
    title: 'Easy Navigation',
    description: 'Use the navigation bar at the top to switch between Dashboard (overview), Opportunity Radar (signal detection), and Reports (saved findings).',
    page: '/',
    position: 'center',
    icon: <Home className="h-6 w-6 text-blue-500" />,
    action: 'modal'
  },
  {
    id: 'dark-mode',
    title: 'Dark Mode Toggle',
    description: 'Prefer a darker interface? Click the moon/sun icon in the top right to switch between light and dark themes. Your preference is saved automatically!',
    page: '/',
    position: 'center',
    icon: <Moon className="h-6 w-6 text-indigo-500" />,
    action: 'modal'
  },
  {
    id: 'dashboard',
    title: 'Dashboard Overview',
    description: 'The Dashboard shows key metrics like active alerts, product suggestions, and monitored categories. Use the quick actions below to get started!',
    page: '/',
    position: 'center',
    icon: <Home className="h-6 w-6 text-blue-500" />,
    action: 'modal'
  },
  {
    id: 'radar-intro',
    title: 'Opportunity Radar',
    description: 'This is where the magic happens! The Opportunity Radar scans multiple data sources to detect consumer pain points, unmet needs, and emerging trends.',
    page: '/radar',
    action: 'navigate',
    navigateTo: '/radar',
    position: 'center',
    icon: <Radio className="h-6 w-6 text-green-500" />
  },
  {
    id: 'scan-button',
    title: 'Start a Scan',
    description: 'Click "Run Scan" to analyze consumer conversations across Reddit, social media, forums, and more. You can customize scan settings with the gear icon!',
    page: '/radar',
    targetSelector: '[data-tour="scan-button"]',
    position: 'bottom',
    icon: <Zap className="h-6 w-6 text-yellow-500" />
  },
  {
    id: 'scan-settings',
    title: 'Customize Your Scan',
    description: 'Choose scan depth, select data sources (Reddit, YouTube, Google Trends, etc.), and filter by product categories to focus on what matters to your brand.',
    page: '/radar',
    targetSelector: '[data-tour="scan-settings"]',
    position: 'bottom',
    icon: <Settings className="h-6 w-6 text-gray-500" />
  },
  {
    id: 'alerts',
    title: 'Review Opportunities',
    description: 'After scanning, you\'ll see a list of opportunities. Each card shows the pain point, urgency level, signal count, and source platforms.',
    page: '/radar',
    targetSelector: '[data-tour="alerts-list"]',
    position: 'top',
    icon: <Target className="h-6 w-6 text-red-500" />
  },
  {
    id: 'scan-history',
    title: 'Scan History',
    description: 'Click the "History" button to view your past scans. Each scan is saved with a timestamp so you can reload and compare results over time.',
    page: '/radar',
    position: 'center',
    icon: <History className="h-6 w-6 text-teal-500" />,
    action: 'modal'
  },
  {
    id: 'filters',
    title: 'Filter Results',
    description: 'Use filters to narrow down opportunities by category, urgency level, or opportunity type. Focus on what\'s most relevant to your brand strategy.',
    page: '/radar',
    targetSelector: '[data-tour="filters"]',
    position: 'bottom',
    icon: <Settings className="h-6 w-6 text-indigo-500" />
  },
  {
    id: 'export',
    title: 'Export Your Findings',
    description: 'Download opportunities as CSV or JSON, or email reports directly to your team. Keep everyone aligned on consumer insights.',
    page: '/radar',
    targetSelector: '[data-tour="export-actions"]',
    position: 'bottom',
    icon: <Download className="h-6 w-6 text-blue-500" />
  },
  {
    id: 'reports-intro',
    title: 'Reports Archive',
    description: 'All your saved scans and exported reports are stored here. Review historical data and track how consumer needs evolve over time.',
    page: '/reports',
    action: 'navigate',
    navigateTo: '/reports',
    position: 'center',
    icon: <FileText className="h-6 w-6 text-purple-500" />
  },
  {
    id: 'complete',
    title: 'You\'re All Set! 🎉',
    description: 'You now know the basics of Project Prism. Start scanning to discover hidden consumer opportunities and drive product innovation!',
    page: 'any',
    position: 'center',
    icon: <CheckCircle2 className="h-8 w-8 text-green-500" />,
    action: 'modal'
  }
];

// ══════════════════════════════════════════════════════════════════════════════
// STORAGE HELPERS
// ══════════════════════════════════════════════════════════════════════════════

const TOUR_STORAGE_KEY = 'prism_onboarding_completed';

function hasTourBeenCompleted(): boolean {
  if (typeof window === 'undefined') return true;
  return localStorage.getItem(TOUR_STORAGE_KEY) === 'true';
}

function markTourCompleted(): void {
  if (typeof window === 'undefined') return;
  localStorage.setItem(TOUR_STORAGE_KEY, 'true');
}

function resetTourProgress(): void {
  if (typeof window === 'undefined') return;
  localStorage.removeItem(TOUR_STORAGE_KEY);
}

// ══════════════════════════════════════════════════════════════════════════════
// TOOLTIP COMPONENT
// ══════════════════════════════════════════════════════════════════════════════

interface TooltipProps {
  step: TourStep;
  currentStep: number;
  totalSteps: number;
  onNext: () => void;
  onPrev: () => void;
  onSkip: () => void;
  position: { top: number; left: number; width: number; height: number } | null;
}

function TourTooltip({ step, currentStep, totalSteps, onNext, onPrev, onSkip, position }: TooltipProps) {
  const isModal = step.action === 'modal' || step.position === 'center' || !position;
  const isFirst = currentStep === 0;
  const isLast = currentStep === totalSteps - 1;

  // Modal style for welcome/complete screens
  if (isModal) {
    return (
      <div className="fixed inset-0 z-[9999] flex items-center justify-center p-4">
        <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onSkip} />
        <div className="relative bg-white rounded-2xl shadow-2xl max-w-md w-full p-8 animate-in fade-in zoom-in duration-300">
          {/* Close button */}
          <button 
            onClick={onSkip}
            className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 transition-colors"
          >
            <X className="h-5 w-5" />
          </button>

          {/* Icon */}
          <div className="flex justify-center mb-6">
            <div className="p-4 bg-gradient-to-br from-blue-100 to-purple-100 rounded-2xl">
              {step.icon}
            </div>
          </div>

          {/* Content */}
          <h2 className="text-2xl font-bold text-center text-gray-900 mb-3">
            {step.title}
          </h2>
          <p className="text-gray-600 text-center mb-8 leading-relaxed">
            {step.description}
          </p>

          {/* Progress */}
          <div className="flex items-center justify-center gap-1.5 mb-6">
            {Array.from({ length: totalSteps }).map((_, i) => (
              <div 
                key={i}
                className={`h-1.5 rounded-full transition-all duration-300 ${
                  i === currentStep 
                    ? 'w-6 bg-blue-600' 
                    : i < currentStep 
                      ? 'w-1.5 bg-blue-400' 
                      : 'w-1.5 bg-gray-200'
                }`}
              />
            ))}
          </div>

          {/* Actions */}
          <div className="flex gap-3">
            {!isFirst && (
              <button
                onClick={onPrev}
                className="flex-1 px-4 py-3 border border-gray-200 rounded-xl text-gray-700 font-medium hover:bg-gray-50 transition-colors flex items-center justify-center gap-2"
              >
                <ChevronLeft className="h-4 w-4" />
                Back
              </button>
            )}
            {isFirst && (
              <button
                onClick={onSkip}
                className="flex-1 px-4 py-3 text-gray-500 hover:text-gray-700 transition-colors"
              >
                Skip Tour
              </button>
            )}
            <button
              onClick={isLast ? onSkip : onNext}
              className="flex-1 px-4 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl font-medium hover:from-blue-700 hover:to-purple-700 transition-all shadow-lg shadow-blue-500/25 flex items-center justify-center gap-2"
            >
              {isLast ? 'Get Started' : isFirst ? "Let's Go!" : 'Next'}
              {!isLast && <ChevronRight className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Positioned tooltip near target element
  const getTooltipPosition = () => {
    if (!position) return {};
    
    const padding = 16;
    const tooltipWidth = 320;
    
    switch (step.position) {
      case 'bottom':
        return {
          top: position.top + position.height + padding,
          left: Math.max(padding, Math.min(position.left + position.width / 2 - tooltipWidth / 2, window.innerWidth - tooltipWidth - padding))
        };
      case 'top':
        return {
          bottom: window.innerHeight - position.top + padding,
          left: Math.max(padding, Math.min(position.left + position.width / 2 - tooltipWidth / 2, window.innerWidth - tooltipWidth - padding))
        };
      case 'left':
        return {
          top: position.top + position.height / 2 - 100,
          right: window.innerWidth - position.left + padding
        };
      case 'right':
        return {
          top: position.top + position.height / 2 - 100,
          left: position.left + position.width + padding
        };
      default:
        return {
          top: position.top + position.height + padding,
          left: Math.max(padding, position.left)
        };
    }
  };

  return (
    <>
      {/* Backdrop with cutout */}
      <div className="fixed inset-0 z-[9998]">
        <svg className="absolute inset-0 w-full h-full">
          <defs>
            <mask id="tour-mask">
              <rect x="0" y="0" width="100%" height="100%" fill="white" />
              {position && (
                <rect
                  x={position.left - 8}
                  y={position.top - 8}
                  width={position.width + 16}
                  height={position.height + 16}
                  rx="12"
                  fill="black"
                />
              )}
            </mask>
          </defs>
          <rect 
            x="0" 
            y="0" 
            width="100%" 
            height="100%" 
            fill="rgba(0,0,0,0.6)" 
            mask="url(#tour-mask)"
          />
        </svg>
        
        {/* Highlight ring */}
        {position && (
          <div 
            className="absolute border-2 border-blue-500 rounded-xl animate-pulse"
            style={{
              top: position.top - 8,
              left: position.left - 8,
              width: position.width + 16,
              height: position.height + 16,
              boxShadow: '0 0 0 4px rgba(59, 130, 246, 0.3)'
            }}
          />
        )}
      </div>

      {/* Tooltip */}
      <div 
        className="fixed z-[9999] w-80 bg-white rounded-xl shadow-2xl p-5 animate-in fade-in slide-in-from-bottom-3 duration-300"
        style={getTooltipPosition()}
      >
        {/* Header */}
        <div className="flex items-start gap-3 mb-3">
          <div className="p-2 bg-blue-50 rounded-lg shrink-0">
            {step.icon || <HelpCircle className="h-5 w-5 text-blue-500" />}
          </div>
          <div className="flex-1">
            <h3 className="font-semibold text-gray-900">{step.title}</h3>
          </div>
          <button 
            onClick={onSkip}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Description */}
        <p className="text-sm text-gray-600 mb-4 leading-relaxed">
          {step.description}
        </p>

        {/* Progress */}
        <div className="flex items-center gap-1 mb-4">
          {Array.from({ length: totalSteps }).map((_, i) => (
            <div 
              key={i}
              className={`h-1 flex-1 rounded-full transition-all duration-300 ${
                i <= currentStep ? 'bg-blue-500' : 'bg-gray-200'
              }`}
            />
          ))}
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between">
          <span className="text-xs text-gray-400">
            {currentStep + 1} of {totalSteps}
          </span>
          <div className="flex gap-2">
            {!isFirst && (
              <button
                onClick={onPrev}
                className="px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 transition-colors flex items-center gap-1"
              >
                <ChevronLeft className="h-3 w-3" />
                Back
              </button>
            )}
            <button
              onClick={isLast ? onSkip : onNext}
              className="px-4 py-1.5 bg-blue-600 text-white text-sm rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center gap-1"
            >
              {isLast ? 'Finish' : 'Next'}
              {!isLast && <ChevronRight className="h-3 w-3" />}
            </button>
          </div>
        </div>
      </div>
    </>
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════════════════════════════

export default function OnboardingTour({ onComplete, forceShow = false }: OnboardingTourProps) {
  const router = useRouter();
  const [isActive, setIsActive] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [targetPosition, setTargetPosition] = useState<{ top: number; left: number; width: number; height: number } | null>(null);

  const step = tourSteps[currentStep];

  // Check if tour should be shown on mount
  useEffect(() => {
    if (forceShow || !hasTourBeenCompleted()) {
      // Small delay to let page render
      setTimeout(() => setIsActive(true), 500);
    }
  }, [forceShow]);

  // Update target element position
  const updateTargetPosition = useCallback(() => {
    if (!step?.targetSelector) {
      setTargetPosition(null);
      return;
    }

    const element = document.querySelector(step.targetSelector);
    if (element) {
      const rect = element.getBoundingClientRect();
      setTargetPosition({
        top: rect.top,
        left: rect.left,
        width: rect.width,
        height: rect.height
      });
    } else {
      setTargetPosition(null);
    }
  }, [step?.targetSelector]);

  // Update position on step change and resize
  useEffect(() => {
    if (!isActive) return;

    updateTargetPosition();
    
    window.addEventListener('resize', updateTargetPosition);
    window.addEventListener('scroll', updateTargetPosition);
    
    return () => {
      window.removeEventListener('resize', updateTargetPosition);
      window.removeEventListener('scroll', updateTargetPosition);
    };
  }, [currentStep, isActive, updateTargetPosition]);

  // Handle navigation steps
  useEffect(() => {
    if (!isActive || !step) return;

    if (step.action === 'navigate' && step.navigateTo && router.pathname !== step.navigateTo) {
      router.push(step.navigateTo).then(() => {
        // Wait for page to load before updating position
        setTimeout(updateTargetPosition, 300);
      });
    }
  }, [currentStep, isActive, router, step, updateTargetPosition]);

  const handleNext = useCallback(() => {
    if (currentStep < tourSteps.length - 1) {
      setCurrentStep(prev => prev + 1);
    }
  }, [currentStep]);

  const handlePrev = useCallback(() => {
    if (currentStep > 0) {
      setCurrentStep(prev => prev - 1);
    }
  }, [currentStep]);

  const handleSkip = useCallback(() => {
    setIsActive(false);
    markTourCompleted();
    onComplete?.();
  }, [onComplete]);

  // Don't render if not active
  if (!isActive || !step) return null;

  return (
    <TourTooltip
      step={step}
      currentStep={currentStep}
      totalSteps={tourSteps.length}
      onNext={handleNext}
      onPrev={handlePrev}
      onSkip={handleSkip}
      position={targetPosition}
    />
  );
}

// ══════════════════════════════════════════════════════════════════════════════
// UTILITY HOOK & EXPORT
// ══════════════════════════════════════════════════════════════════════════════

export function useOnboardingTour() {
  const [showTour, setShowTour] = useState(false);

  const startTour = useCallback(() => {
    resetTourProgress();
    setShowTour(true);
  }, []);

  const endTour = useCallback(() => {
    setShowTour(false);
  }, []);

  return {
    showTour,
    startTour,
    endTour,
    TourComponent: showTour ? <OnboardingTour forceShow onComplete={endTour} /> : null
  };
}

export { resetTourProgress, hasTourBeenCompleted };
