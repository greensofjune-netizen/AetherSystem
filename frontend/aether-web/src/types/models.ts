export type WorkspaceStatus = 'Running' | 'Suspended' | 'Starting';

export interface Workspace {
  id: string;
  name: string;
  branch: string;
  runtime: string;
  activity: string;
  status: WorkspaceStatus;
}

export interface EditorFile {
  path: string;
  language: string;
  diagnostic: string;
  state: string;
}

export interface ChatMessage {
  id: string;
  languageMode: string;
  prompt: string;
  responseState: string;
  review: string;
}

export interface Job {
  id: string;
  commit: string;
  check: string;
  preview: string;
  state: string;
}

export interface CurrentUser {
  id: string;
  name: string;
  initials: string;
}
