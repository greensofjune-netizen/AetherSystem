import type { ReactNode } from 'react';
import {
  Body1,
  Button,
  Card,
  MessageBar,
  Skeleton,
  SkeletonItem,
  Title3,
} from '@fluentui/react-components';
import { ArrowClockwiseRegular, BoxRegular, FolderOpenRegular } from '@fluentui/react-icons';
import type { ApiResource } from '../api/resource';

interface DataStateProps {
  resource: ApiResource<unknown>;
  onRetry: () => void;
  emptyTitle?: string;
  emptyDescription?: string;
  emptyAction?: ReactNode;
}

export function DataStatePanel({
  resource,
  onRetry,
  emptyTitle = 'Nothing here yet',
  emptyDescription = 'New activity will appear here when it is available.',
  emptyAction,
}: DataStateProps) {
  if (resource.kind === 'loading') {
    return (
      <Card className="state-panel" aria-label="Loading content">
        <Skeleton>
          <SkeletonItem size={32} />
          <SkeletonItem />
          <SkeletonItem />
          <SkeletonItem />
        </Skeleton>
      </Card>
    );
  }

  if (resource.kind === 'error') {
    return (
      <MessageBar intent="error" className="state-message">
        <div className="message-content">
          <Body1>{resource.message}</Body1>
          <Button appearance="secondary" icon={<ArrowClockwiseRegular />} onClick={onRetry}>Retry</Button>
        </div>
      </MessageBar>
    );
  }

  if (resource.kind === 'empty') {
    return (
      <Card className="empty-panel">
        <span className="empty-icon" aria-hidden="true"><BoxRegular /></span>
        <Title3>{emptyTitle}</Title3>
        <Body1>{emptyDescription}</Body1>
        {emptyAction}
      </Card>
    );
  }

  return null;
}

export function SectionHeading({ icon, title, detail }: { icon: ReactNode; title: string; detail?: string }) {
  return (
    <div className="section-heading">
      <span className="section-heading-icon" aria-hidden="true">{icon ?? <FolderOpenRegular />}</span>
      <div>
        <Title3>{title}</Title3>
        {detail && <Body1 className="muted-copy">{detail}</Body1>}
      </div>
    </div>
  );
}