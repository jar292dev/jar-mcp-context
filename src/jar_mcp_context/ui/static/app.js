function app() {
  return {
    // Theme
    theme: 'dark',

    // Views
    view: 'list',

    // Projects
    projects: [],
    project: 'global',

    // Categories
    categoryKeys: ['sessions', 'tasks', 'problems', 'notes', 'patterns', 'refs'],
    categoryLabels: { sessions: 'Sessions', tasks: 'Tasks', problems: 'Problems', notes: 'Notes', patterns: 'Patterns', refs: 'Refs' },
    categories: [],
    category: 'all',

    // Entries list
    entries: [],
    selectedEntry: null,
    entryId: null,
    search: '',
    tagsFilter: '',
    sort: 'updated_at',
    order: 'desc',
    page: 1,
    pageSize: 20,
    total: 0,
    totalPages: 1,

    // UI state
    loading: false,
    error: '',
    toast: '',
    deleteTarget: null,
    saving: false,

    // Edit form
    editForm: { id: '', title: '', category: 'notes', tags: '', description: '', status: '', content: '', file_ref: '' },

    // ---- Init ----
    init() {
      const saved = localStorage.getItem('jar-mcp-context-theme') || 'dark';
      this.theme = saved;
      document.documentElement.setAttribute('data-theme', saved);
      window.addEventListener('popstate', () => this.applyState());
      this.$watch('project', () => this.setSelectValue());
      if (location.pathname === '/' || !location.pathname) {
        history.replaceState({}, '', '/projects/global/all');
      }
      this.applyState();
      this.fetchProjects();
    },

    setSelectValue() {
      this.$nextTick(() => {
        const el = this.$refs?.projectSelect;
        if (el) el.value = this.project;
      });
    },

    toggleTheme() {
      this.theme = this.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', this.theme);
      localStorage.setItem('jar-mcp-context-theme', this.theme);
    },

    // ---- URL Routing ----
    parsePath() {
      const parts = location.pathname.split('/').filter(Boolean);
      const params = {};
      if (location.search) {
        new URLSearchParams(location.search).forEach((v, k) => { params[k] = v; });
      }
      let project = 'global', category = null, id = null, action = null;
      if (parts[0] === 'projects') {
        project = parts[1] || 'global';
        if (parts[2] === 'new') { action = 'new'; }
        else if (parts[2]) { category = parts[2]; }
        if (parts[3]) { id = parts[3]; }
        if (parts[4] === 'edit') { action = 'edit'; }
      } else if (parts[0]) {
        project = parts[0];
        if (parts[1] === 'new') { action = 'new'; }
        else if (parts[1]) { category = parts[1]; }
        if (parts[2]) { id = parts[2]; }
        if (parts[3] === 'edit') { action = 'edit'; }
      }
      if (!category && action !== 'new') category = 'all';
      if (id && !action) action = 'detail';
      let view;
      if (action === 'new') view = 'create';
      else if (action === 'edit') view = 'edit';
      else if (action === 'detail') view = 'detail';
      else view = 'list';

      return { project, category, id, action, view, params };
    },

    buildPath(project, category, id, action, params) {
      let path = `/projects/${project}`;
      if (action === 'new') {
        path += '/new';
      } else if (id) {
        path += `/${category || 'all'}`;
        path += `/${id}`;
        if (action === 'edit') path += '/edit';
      } else if (category && category !== 'all') {
        path += `/${category}`;
      } else {
        path += '/all';
      }
      if (params) {
        const qs = new URLSearchParams();
        const keys = ['page', 'page_size', 'search', 'tags', 'sort', 'order'];
        for (const key of keys) {
          if (params[key] !== undefined && params[key] !== null && params[key] !== '') {
            qs.set(key, params[key]);
          }
        }
        const qsStr = qs.toString();
        if (qsStr) path += `?${qsStr}`;
      }

      return path;
    },

    pushState(nav) {

      const url = this.buildPath(nav.project, nav.category, nav.id, nav.action, nav.params);
      history.pushState({}, '', url);
      this.applyState();
    },

    replaceState(nav) {

      const url = this.buildPath(nav.project, nav.category, nav.id, nav.action, nav.params);
      history.replaceState({}, '', url);
      this.applyState();
    },

    applyState() {
      const s = this.parsePath();
      this.project = s.project;
      this.category = (s.view === 'create' && !s.category) ? null : (s.category || null);
      this.entryId = s.id || null;
      this.view = s.view;
      this.search = s.params.search || '';
      this.tagsFilter = s.params.tags || '';
      this.sort = s.params.sort || 'updated_at';
      this.order = s.params.order || 'desc';
      this.page = parseInt(s.params.page) || 1;
      this.pageSize = parseInt(s.params.page_size) || 20;

      if (this.projects.length > 0) { this.fetchCategories(); }

      if (s.view === 'create') {

        this.selectedEntry = null;
        this.editForm = { id: '', title: '', category: 'notes', tags: '', description: '', status: '', content: '', file_ref: '' };
      } else if (s.view === 'edit' && s.id) {

        this.fetchEntryForEdit(s.category, s.id);
      } else if (s.view === 'detail' && s.id) {

        this.fetchEntry(s.category, s.id);
      } else {

        this.selectedEntry = null;
        this.fetchEntries();
      }
    },

    // ---- Navigation actions ----
    navigateTo(event) {
      const el = event.currentTarget;
      const href = el.getAttribute('href') || el.getAttribute('data-href');
      if (!href || href === '#') return;
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
      event.preventDefault();
      history.pushState({}, '', href);
      this.applyState();
    },

    onProjectChange(value) {

      if (!value || value === this.project) return;
      const url = this.buildPath(value, 'all');
      history.pushState({}, '', url);
      this.applyState();
    },

    goPage(p) {

      if (p < 1 || p > this.totalPages) return;
      const params = {};
      if (this.search) params.search = this.search;
      if (this.tagsFilter) params.tags = this.tagsFilter;
      if (this.sort !== 'updated_at') params.sort = this.sort;
      if (this.order !== 'desc') params.order = this.order;
      if (p > 1) params.page = p;
      this.replaceState({ project: this.project, category: this.category, params });
    },

    onFilterChange() {

      const params = {};
      if (this.search) params.search = this.search;
      if (this.tagsFilter) params.tags = this.tagsFilter;
      if (this.sort !== 'updated_at') params.sort = this.sort;
      if (this.order !== 'desc') params.order = this.order;
      this.replaceState({ project: this.project, category: this.category, params });
    },

    onSearchInput(value) {

      this.search = value;
      this.onFilterChange();
    },

    onTagsInput(value) {

      this.tagsFilter = value;
      this.onFilterChange();
    },

    onSortChange(value) {

      this.sort = value;
      this.onFilterChange();
    },

    onOrderChange(value) {

      this.order = value;
      this.onFilterChange();
    },

    openEdit() {
      try {
        if (!this.selectedEntry?.id) {

          return;
        }

        this.editForm = {
          id: this.selectedEntry.id,
          title: this.selectedEntry.title || '',
          category: this.selectedEntry.category || 'notes',
          tags: (Array.isArray(this.selectedEntry.tags) ? this.selectedEntry.tags : []).join(', '),
          description: this.selectedEntry.description || '',
          status: this.selectedEntry.status || '',
          content: this.selectedEntry.content || '',
          file_ref: this.selectedEntry.file_ref || '',
        };
        const url = this.buildPath(this.project, this.selectedEntry.category, this.selectedEntry.id, 'edit');
        history.pushState({}, '', url);
        this.applyState();
      } catch (e) {
        console.error('[openEdit] error', e);
        this.showToast('Error: ' + e.message);
      }
    },

    // ---- Breadcrumbs ----
    get breadcrumbs() {
      const crumbs = [
        { label: this.project, href: this.buildPath(this.project, 'all') },
      ];
      if (this.view === 'create') {
        crumbs.push({ label: 'New entry', href: null });
      } else {
        const cat = this.category || 'all';
        crumbs.push({
          label: cat !== 'all' ? (this.categoryLabels[cat] || cat) : 'All',
          href: this.buildPath(this.project, cat),
        });
        if ((this.view === 'detail' || this.view === 'edit') && this.selectedEntry) {
          crumbs.push({ label: this.selectedEntry.id, href: null });
        }
        if (this.view === 'edit') {
          crumbs.push({ label: 'Edit', href: null });
        }
      }
      return crumbs;
    },

    // ---- Data fetching ----
    async api(path, options = {}) {
      try {
        const res = await fetch(path, {
          headers: { 'Content-Type': 'application/json', 'Accept': 'application/json', ...options.headers },
          ...options,
        });
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.error || `HTTP ${res.status}`);
        }
        return await res.json();
      } catch (e) {
        if (e.message !== 'Aborted') {
          this.error = e.message;
          this.showToast('Error: ' + e.message);
        }
        throw e;
      }
    },

    async fetchProjects() {

      const projects = await this.api('/api/projects');
      this.projects = projects;
      this.setSelectValue();
      this.fetchCategories();
    },

    async fetchCategories() {

      const promises = this.categoryKeys.map(async (key) => {
        try {
          const data = await this.api(`/api/entries?project=${encodeURIComponent(this.project)}&category=${key}&page_size=1`);
          return { key, count: data.total || 0 };
        } catch { return { key, count: 0 }; }
      });
      const counts = await Promise.all(promises);
      const totalAll = counts.reduce((sum, c) => sum + c.count, 0);
      this.categories = [
        { key: 'all', label: 'All', count: totalAll },
        ...counts.map(c => ({ key: c.key, label: this.categoryLabels[c.key] || c.key, count: c.count })),
      ];
    },

    async fetchEntries() {

      this.loading = true;
      this.error = '';
      try {
        const params = new URLSearchParams({
          project: this.project,
          sort: this.sort, order: this.order,
          page: this.page, page_size: this.pageSize,
        });
        if (this.category && this.category !== 'all') params.set('category', this.category);
        if (this.search) params.set('search', this.search);
        if (this.tagsFilter) params.set('tags', this.tagsFilter);
        const data = await this.api(`/api/entries?${params}`);
        this.entries = data.entries || [];
        this.total = data.total || 0;
        this.totalPages = data.total_pages || 1;
        this.page = data.page || 1;
      } catch (e) {
        this.entries = []; this.total = 0;
      } finally { this.loading = false; }
    },

    async fetchEntry(category, id) {

      try {
        const cat = category || (this.categoryKeys.includes(this.category) ? this.category : 'notes');
        const entry = await this.api(`/api/entries/${encodeURIComponent(cat)}/${encodeURIComponent(id)}?project=${encodeURIComponent(this.project)}`);

        this.selectedEntry = entry;
      } catch (e) {
        console.error('[fetchEntry] failed', { id, category, project: this.project, error: e.message });
        this.showToast('Failed to load entry: ' + e.message);
      }
    },

    async fetchEntryForEdit(category, id) {

      try {
        const cat = category || (this.categoryKeys.includes(this.category) ? this.category : 'notes');
        const entry = await this.api(`/api/entries/${encodeURIComponent(cat)}/${encodeURIComponent(id)}?project=${encodeURIComponent(this.project)}`);

        this.selectedEntry = entry;
        this.editForm = {
          id: entry.id,
          title: entry.title || '',
          category: entry.category || 'notes',
          tags: (Array.isArray(entry.tags) ? entry.tags : []).join(', '),
          description: entry.description || '',
          status: entry.status || '',
          content: entry.content || '',
          file_ref: entry.file_ref || '',
        };
      } catch (e) {
        console.error('[fetchEntryForEdit] failed', e);
        this.showToast('Failed to load entry: ' + e.message);
      }
    },

    refreshAll() {

      this.fetchCategories();
      this.fetchEntries();
      this.showToast('Refreshed');
    },

    // ---- Markdown ----
    renderMarkdown(content) {
      if (!content) return '';
      try {
        if (typeof marked !== 'undefined' && marked.parse) return marked.parse(content);
        return '<pre>' + content.replace(/</g, '&lt;') + '</pre>';
      } catch { return '<pre>' + content.replace(/</g, '&lt;') + '</pre>'; }
    },

    // ---- CRUD ----
    async saveEntry() {

      this.saving = true; this.error = '';
      try {
        const body = {
          id: this.editForm.id, title: this.editForm.title,
          category: this.editForm.category,
          tags: this.editForm.tags ? this.editForm.tags.split(',').map(t => t.trim()).filter(Boolean) : [],
          description: this.editForm.description,
          status: this.editForm.status || null,
          project: this.project,
        };
        if (this.editForm.category === 'refs') {
          body.file_ref = this.editForm.file_ref;
        } else {
          body.content = this.editForm.content;
        }
        if (this.view === 'edit') {
          delete body.id; delete body.category; delete body.project;
          await this.api(
            `/api/entries/${encodeURIComponent(this.editForm.category)}/${encodeURIComponent(this.editForm.id)}?project=${encodeURIComponent(this.project)}`,
            { method: 'PUT', body: JSON.stringify(body) }
          );
          this.showToast('Entry updated');
        } else {
          await this.api('/api/entries', { method: 'POST', body: JSON.stringify(body) });
          this.showToast('Entry created');
        }

        this.pushState({ project: this.project, category: this.category || 'all' });
      } catch (e) { this.error = e.message; }
      finally { this.saving = false; }
    },

    confirmDelete() {

      if (!this.selectedEntry) return;
      this.deleteTarget = this.selectedEntry.id;
    },

    async doDelete() {

      if (!this.deleteTarget || !this.selectedEntry) return;
      try {
        await this.api(
          `/api/entries/${encodeURIComponent(this.selectedEntry.category)}/${encodeURIComponent(this.deleteTarget)}?project=${encodeURIComponent(this.project)}`,
          { method: 'DELETE' }
        );
        this.showToast('Entry deleted');
        this.deleteTarget = null;
        this.selectedEntry = null; this.entryId = null;
        this.pushState({ project: this.project, category: this.category || 'all' });
      } catch (e) { this.error = e.message; this.deleteTarget = null; }
    },

    // ---- Helpers ----
    friendlyDate(iso) {
      if (!iso) return '';
      try {
        const d = new Date(iso);
        return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
      } catch { return iso; }
    },

    showToast(msg) {
      this.toast = msg;
      setTimeout(() => { this.toast = ''; }, 3000);
    },

    get pageNumbers() {
      const pages = [];
      const start = Math.max(1, this.page - 2);
      const end = Math.min(this.totalPages, this.page + 2);
      for (let i = start; i <= end; i++) pages.push(i);
      return pages;
    },
  };
}
