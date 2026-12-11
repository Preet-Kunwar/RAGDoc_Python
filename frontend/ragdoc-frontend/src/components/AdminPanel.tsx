import React, { useState, useEffect, useCallback } from 'react';
import {
  Shield, Trash2, RefreshCw, FileText, Users, Search,
  Loader2, AlertCircle, CheckCircle, Clock, User as UserIcon,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { clsx } from 'clsx';
import { adminApi } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { useDocumentStore } from '../store/documentStore';
import type { DocumentMetadataDto, DocumentStatus, UserDto } from '../types';

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

const STATUS_BADGE: Record<DocumentStatus, { icon: React.ReactNode; classes: string; label: string }> = {
  INDEXED: {
    icon: <CheckCircle className="w-3 h-3" />,
    classes: 'text-emerald-400 bg-emerald-400/10 border-emerald-400/20',
    label: 'Indexed',
  },
  PROCESSING: {
    icon: <Loader2 className="w-3 h-3 animate-spin" />,
    classes: 'text-amber-400 bg-amber-400/10 border-amber-400/20',
    label: 'Processing',
  },
  UPLOADING: {
    icon: <Clock className="w-3 h-3" />,
    classes: 'text-blue-400 bg-blue-400/10 border-blue-400/20',
    label: 'Uploading',
  },
  FAILED: {
    icon: <AlertCircle className="w-3 h-3" />,
    classes: 'text-red-400 bg-red-400/10 border-red-400/20',
    label: 'Failed',
  },
};

const AdminPanel: React.FC = () => {
  const { user } = useAuthStore();
  const { fetchDocuments } = useDocumentStore();

  const [section, setSection] = useState<'documents' | 'users'>('documents');
  const [allDocs, setAllDocs] = useState<DocumentMetadataDto[]>([]);
  const [users, setUsers] = useState<UserDto[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [updatingUserId, setUpdatingUserId] = useState<string | number | null>(null);

  const loadAdminData = useCallback(async () => {
    if (user?.role !== 'ADMIN') return;
    setIsLoading(true);
    try {
      const [docsRes, usersRes] = await Promise.all([
        adminApi.getAllDocuments(),
        adminApi.getUsers(),
      ]);
      if (docsRes.success) setAllDocs(docsRes.data || []);
      if (usersRes.success) setUsers(usersRes.data || []);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Failed to load admin data';
      toast.error(msg);
    } finally {
      setIsLoading(false);
    }
  }, [user?.role]);

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) {
        void loadAdminData();
      }
    });
    return () => {
      cancelled = true;
    };
  }, [loadAdminData]);

  if (user?.role !== 'ADMIN') {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-[#0f172a] text-center p-6">
        <div className="w-16 h-16 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center mb-4">
          <Shield className="w-8 h-8 text-red-400" />
        </div>
        <h2 className="text-lg font-semibold text-white mb-1">Access Denied</h2>
        <p className="text-sm text-slate-400 max-w-sm">
          Administrator privileges (ADMIN role) are required to access this panel.
        </p>
      </div>
    );
  }

  const handleDeleteDocument = async (doc: DocumentMetadataDto) => {
    if (confirmDeleteId !== doc.id) {
      setConfirmDeleteId(doc.id);
      setTimeout(() => {
        setConfirmDeleteId((prev) => (prev === doc.id ? null : prev));
      }, 3000);
      return;
    }

    setDeletingId(doc.id);
    try {
      await adminApi.deleteDocument(doc.id);
      setAllDocs((prev) => prev.filter((item) => item.id !== doc.id));
      setConfirmDeleteId(null);
      toast.success(`Deleted "${doc.filename}" and purged its vector embeddings`);
      await fetchDocuments();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Failed to delete document';
      toast.error(msg);
    } finally {
      setDeletingId(null);
    }
  };

  const handleToggleRole = async (targetUser: UserDto) => {
    const nextRole = targetUser.role === 'ADMIN' ? 'USER' : 'ADMIN';
    setUpdatingUserId(targetUser.id);
    try {
      const res = await adminApi.updateUserRole(targetUser.id, nextRole);
      if (res.success && res.data) {
        setUsers((prev) => prev.map((u) => (String(u.id) === String(targetUser.id) ? res.data : u)));
        toast.success(`Updated ${targetUser.username} role to ${nextRole}`);
      }
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Failed to update user role';
      toast.error(msg);
    } finally {
      setUpdatingUserId(null);
    }
  };

  const filteredDocs = searchTerm.trim()
    ? allDocs.filter((doc) => {
        const q = searchTerm.toLowerCase();
        return (
          doc.filename.toLowerCase().includes(q) ||
          (doc.ownerUsername ?? '').toLowerCase().includes(q) ||
          (doc.ownerEmail ?? '').toLowerCase().includes(q)
        );
      })
    : allDocs;

  return (
    <div className="flex flex-col h-full overflow-hidden bg-[#0f172a]">
      {/* Header */}
      <div className="px-6 py-4 border-b border-[#1e293b] flex-shrink-0 bg-[#111827]">
        <div className="flex items-center justify-between gap-3 flex-wrap mb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-indigo-500/20 border border-indigo-500/30 rounded-xl flex items-center justify-center">
              <Shield className="w-4 h-4 text-indigo-400" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">Admin Control Panel</h2>
              <p className="text-xs text-slate-400">
                Role-Based Access Control · Manage all user documents and permissions
              </p>
            </div>
          </div>

          <button
            onClick={loadAdminData}
            disabled={isLoading}
            className="flex items-center gap-1.5 text-xs border border-[#334155] hover:border-[#475569] text-slate-300 hover:text-white px-3 py-1.5 rounded-lg transition-colors cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={clsx('w-3.5 h-3.5', isLoading && 'animate-spin')} />
            Refresh
          </button>
        </div>

        {/* Section switcher + Search */}
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-1 bg-[#1e293b] border border-[#334155] rounded-xl p-1">
            <button
              onClick={() => setSection('documents')}
              className={clsx(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer',
                section === 'documents'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              )}
            >
              <FileText className="w-3.5 h-3.5" />
              All Documents ({allDocs.length})
            </button>
            <button
              onClick={() => setSection('users')}
              className={clsx(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer',
                section === 'users'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              )}
            >
              <Users className="w-3.5 h-3.5" />
              Users ({users.length})
            </button>
          </div>

          {section === 'documents' && (
            <div className="flex items-center gap-2 bg-[#1e293b] border border-[#334155] rounded-xl px-3 py-1.5 w-full sm:w-72 focus-within:border-indigo-500/50">
              <Search className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Filter by file or owner…"
                className="flex-1 bg-transparent text-xs text-white placeholder-slate-500 outline-none"
              />
            </div>
          )}
        </div>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-6">
        {isLoading ? (
          <div className="flex flex-col items-center justify-center h-64 gap-3">
            <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
            <p className="text-sm text-slate-400">Loading admin resources…</p>
          </div>
        ) : section === 'documents' ? (
          filteredDocs.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-64 text-center">
              <FileText className="w-10 h-10 text-slate-600 mb-3" />
              <p className="text-sm font-medium text-slate-300">No documents found</p>
              <p className="text-xs text-slate-500 mt-1">
                {searchTerm ? 'Try a different search filter' : 'No users have uploaded documents yet'}
              </p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {filteredDocs.map((doc) => {
                const badge = STATUS_BADGE[doc.status] || STATUS_BADGE.INDEXED;
                const isConfirming = confirmDeleteId === doc.id;
                const isDeleting = deletingId === doc.id;

                return (
                  <div
                    key={doc.id}
                    className="flex items-center justify-between gap-4 p-4 rounded-xl bg-[#1e293b] border border-[#334155] hover:border-[#475569] transition-all"
                  >
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <div className="p-2 rounded-lg bg-[#0f172a] border border-[#334155] flex-shrink-0">
                        <FileText className="w-4 h-4 text-indigo-400" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <p className="text-sm font-semibold text-white truncate">{doc.filename}</p>
                          <span
                            className={clsx(
                              'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border',
                              badge.classes
                            )}
                          >
                            {badge.icon}
                            {badge.label}
                          </span>
                        </div>

                        <div className="flex items-center gap-3 mt-1.5 flex-wrap text-xs text-slate-400">
                          <span className="inline-flex items-center gap-1 text-indigo-300 font-medium">
                            <UserIcon className="w-3 h-3" />
                            {doc.ownerUsername ?? `User #${doc.userId ?? '?'}`}
                          </span>
                          {doc.ownerEmail && <span className="text-slate-500">{doc.ownerEmail}</span>}
                          <span>· {formatBytes(doc.fileSize)}</span>
                          {doc.totalChunks != null && <span>· {doc.totalChunks} chunks</span>}
                          {doc.totalPages != null && <span>· {doc.totalPages} pages</span>}
                          <span className="text-slate-500">· {formatDate(doc.createdAt)}</span>
                        </div>
                      </div>
                    </div>

                    <button
                      onClick={() => handleDeleteDocument(doc)}
                      disabled={isDeleting}
                      className={clsx(
                        'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer flex-shrink-0 disabled:opacity-50',
                        isConfirming
                          ? 'bg-red-600 hover:bg-red-500 text-white'
                          : 'bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/25'
                      )}
                    >
                      {isDeleting ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Trash2 className="w-3.5 h-3.5" />
                      )}
                      <span>{isConfirming ? 'Confirm Delete' : 'Delete'}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          )
        ) : (
          <div className="space-y-2.5">
            {users.map((u) => {
              const isSelf = String(u.id) === String(user.id);
              const isUpdating = String(updatingUserId) === String(u.id);

              return (
                <div
                  key={u.id}
                  className="flex items-center justify-between gap-4 p-4 rounded-xl bg-[#1e293b] border border-[#334155]"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-xs font-bold text-white flex-shrink-0">
                      {u.username.slice(0, 2).toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-semibold text-white truncate">{u.username}</p>
                        <span
                          className={clsx(
                            'text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full border',
                            u.role === 'ADMIN'
                              ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/30'
                              : 'bg-slate-800 text-slate-300 border-slate-700'
                          )}
                        >
                          {u.role}
                        </span>
                        {isSelf && (
                          <span className="text-[10px] text-emerald-400 font-medium">(You)</span>
                        )}
                      </div>
                      <p className="text-xs text-slate-400 truncate mt-0.5">{u.email}</p>
                    </div>
                  </div>

                  <button
                    onClick={() => handleToggleRole(u)}
                    disabled={isSelf || isUpdating}
                    title={isSelf ? 'Cannot change your own role here' : 'Switch role'}
                    className="px-3 py-1.5 rounded-lg text-xs font-medium border border-[#334155] hover:border-indigo-500/50 text-slate-300 hover:text-white transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                  >
                    {isUpdating ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : u.role === 'ADMIN' ? (
                      'Demote to USER'
                    ) : (
                      'Promote to ADMIN'
                    )}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminPanel;

