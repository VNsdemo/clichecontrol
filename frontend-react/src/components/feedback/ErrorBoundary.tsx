import React from 'react';

type ErrorBoundaryProps = { children: React.ReactNode; onError?: (error: Error, info: React.ErrorInfo) => void };
type ErrorBoundaryState = { error: Error | null };

export default class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    this.props.onError?.(error, info);
  }

  render() {
    if (this.state.error) {
      return (
        <main className="cc-fatal-error" role="alert">
          <span className="cc-eyebrow">FALHA NA INTERFACE</span>
          <h1>Não foi possível renderizar esta tela.</h1>
          <p>Os dados do sistema não foram alterados por esta falha. Tente recarregar a interface.</p>
          <pre>{String(this.state.error?.message || this.state.error)}</pre>
          <div>
            <button type="button" onClick={() => this.setState({ error: null })}>Tentar novamente</button>
            <button type="button" onClick={() => window.location.reload()}>Recarregar aplicação</button>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}
