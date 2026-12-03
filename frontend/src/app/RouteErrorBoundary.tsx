import { Component, type ReactNode } from 'react';
import { useLocation } from 'react-router-dom';
import { useT } from '../i18n/useT';
import { Button } from '../components/ui';

type Props = { children: ReactNode; title: string; body: string; retry: string };

class Boundary extends Component<Props, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="rounded-card bg-errorBg p-3">
        <p className="text-base font-bold text-error">! {this.props.title}</p>
        <p className="mt-1 text-sm text-error">{this.props.body}</p>
        <Button className="mt-2" variant="danger" onClick={() => this.setState({ failed: false })}>{this.props.retry}</Button>
      </div>
    );
  }
}

/** One error boundary per route (Guidelines §5): a rendering bug never blanks the whole app. */
export function RouteErrorBoundary({ children }: { children: ReactNode }) {
  const { t } = useT();
  const { pathname } = useLocation();
  // keyed by route: navigating away resets the boundary
  return <Boundary key={pathname} title={t.errorTitle} body={t.renderError} retry={t.retry}>{children}</Boundary>;
}
