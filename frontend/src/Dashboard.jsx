import React, { useEffect, useState } from 'react';
import {
  Sprout,
  LayoutDashboard,
  FolderOpen,
  Landmark,
  Handshake,
  MessageSquare,
  ChartNoAxesCombined,
  Star,
  Bookmark,
  ShoppingBasket,
  PackageCheck,
  LogOut,
  ChevronRight,
  Plus,
  Search,
  Menu,
  X,
  ArrowUpRight,
  Leaf,
  Tractor,
  Wallet,
  Check,
  Clock3,
  MapPin,
  RefreshCw,
  CircleAlert,
  Send,
  Image,
  UserRound,
  Store,
  Boxes
} from 'lucide-react';
import { api } from './api.js';

// Formatting helpers
const cash = v => '৳' + Number(v || 0).toLocaleString('en-BD', {
  maximumFractionDigits: 2
});
const qty = v => Number(v || 0).toLocaleString('en-BD', {
  maximumFractionDigits: 3
});
const date = v => v ? new Date(v).toLocaleDateString('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric'
}) : '—';
const day = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const name = u => u?.name?.replace(' (Demo)', '') || 'User';

// Role-based sidebar navigation
const nav = {
  farmer: [
    ['overview', 'Overview', LayoutDashboard],
    ['projects', 'My projects', FolderOpen],
    ['investments', 'Investments', Landmark],
    ['negotiations', 'Negotiations', Handshake],
    ['messages', 'Messages', MessageSquare],
    ['farm', 'Farm management', Tractor],
    ['market', 'Crop listings', Store],
    ['orders', 'Orders', PackageCheck],
    ['reviews', 'Reviews', Star]
  ],
  investor: [
    ['overview', 'Overview', LayoutDashboard],
    ['projects', 'Discover projects', FolderOpen],
    ['investments', 'My investments', Landmark],
    ['negotiations', 'Negotiations', Handshake],
    ['messages', 'Messages', MessageSquare],
    ['watchlist', 'Watchlist', Bookmark],
    ['reviews', 'Reviews', Star]
  ],
  buyer: [
    ['overview', 'Overview', LayoutDashboard],
    ['market', 'Crop marketplace', ShoppingBasket],
    ['orders', 'My orders', PackageCheck]
  ]
};

// API data fetching and loading/error states
function useLoad(paths, version = 0) {
  const [state, set] = useState({
    loading: true,
    data: {},
    error: '',
    key: null,
    version: null
  });
  const key = JSON.stringify(paths);
  useEffect(() => {
    let alive = true;
    set({
      loading: true,
      data: {},
      error: '',
      key,
      version
    });
    Promise.all(Object.entries(paths).map(async ([k, p]) => [k, await api(p)])).then(entries => alive && set({
      loading: false,
      data: Object.fromEntries(entries),
      error: '',
      key,
      version
    })).catch(e => alive && set({
      loading: false,
      data: {},
      error: e.message,
      key,
      version
    }));
    return () => {
      alive = false;
    };
  }, [key, version]);
  return state.key !== key || state.version !== version ? {
    loading: true,
    data: {},
    error: ''
  } : state;
}
function Load({
  state,
  children
}) {
  return state.loading ? <div className="empty-state">
    <RefreshCw size={22} className="animate-spin" />
    <p>Loading…</p>
  </div> : state.error ? <div className="alert error">
    <CircleAlert size={18} />
    {state.error}
  </div> : children(state.data);
}

// Reusable UI components
function Badge({
  value
}) {
  const green = ['Completed', 'Confirmed', 'Available', 'Verified', 'Funded', 'Agreed', 'Accepted', 'In Progress'].includes(value);
  return <span className={`badge ${green ? 'good' : ['Rejected', 'Cancelled', 'Sold Out', 'Hidden'].includes(value) ? 'quiet' : 'waiting'}`}>{value}</span>;
}
function Action({
  children,
  onClick,
  primary = false,
  disabled = false
}) {
  return <button
    type="button"
    className={primary ? 'btn btn-primary' : 'btn btn-secondary'}
    onClick={onClick}
    disabled={disabled}
  >{children}</button>;
}
function Empty({
  text = 'Nothing to display yet.'
}) {
  return <div className="empty-state">
    <Leaf size={27} strokeWidth={1.4} />
    <p>{text}</p>
  </div>;
}
function Panel({
  title,
  action,
  children
}) {
  return <section className="work-panel">
    <header>
      <h2>{title}</h2>
      {action}
    </header>
    {children}
  </section>;
}
function Stat({
  label,
  value,
  icon: Icon,
  detail
}) {
  return <div className="stat">
    <div className="stat-top">
      <span>{label}</span>
      <span className="stat-icon">
        <Icon size={19} />
      </span>
    </div>
    <strong>{value}</strong>
    {detail && <small>{detail}</small>}
  </div>;
}
function Table({
  headers,
  rows
}) {
  return rows.length ? <div className="table-scroll">
    <table>
      <thead>
        <tr>
          {headers.map(x => <th key={x}>{x}</th>)}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => <tr key={i}>
          {r.map((v, j) => <td key={j}>{v}</td>)}
        </tr>)}
      </tbody>
    </table>
  </div> : <Empty />;
}
function PageTitle({
  title,
  description,
  action
}) {
  return <div className="page-title">
    <div>
      <h1>{title}</h1>
      {description && <p>{description}</p>}
    </div>
    {action}
  </div>;
}

// Reusable form dialog
function Modal({
  spec,
  onClose,
  onDone
}) {
  const [data, setData] = useState(() => Object.fromEntries(spec.fields.map(f => [f.key, f.initial ?? '']))),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('');
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErr('');
    try {
      let values = {
        ...data
      };
      for (const f of spec.fields) {
        if (f.type === 'number' && f.asNumber) values[f.key] = Number(values[f.key]);
        if (f.type === 'select' && f.asNumber) values[f.key] = Number(values[f.key]);
        if (f.optional && values[f.key] === '') values[f.key] = null;
      }
      await spec.submit(values);
      onDone(spec.success || 'Saved successfully.');
      onClose();
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }
  return <div
    className="modal-backdrop"
    onClick={e => {
      if (e.target === e.currentTarget && !busy) onClose();
    }}
  >
    <section
      className="modal"
      role="dialog"
      aria-modal="true"
      aria-label={spec.title}
    >
      <header>
        <h2>{spec.title}</h2>
        <button
          onClick={onClose}
          disabled={busy}
          aria-label="Close"
        >
          <X size={22} />
        </button>
      </header>
      {spec.description && <p>{spec.description}</p>}
      {err && <div className="alert error">{err}</div>}
      <form onSubmit={submit} className="form-stack">
        {spec.fields.map(f => <label className="field" key={f.key}>
          <span>{f.label}</span>
          {f.type === 'textarea' ? <textarea
            required={!f.optional}
            value={data[f.key]}
            onChange={e => setData({
              ...data,
              [f.key]: e.target.value
            })}
            rows={3}
          /> : f.type === 'select' ? <select
            required={!f.optional}
            value={data[f.key]}
            onChange={e => setData({
              ...data,
              [f.key]: e.target.value
            })}
          >
            <option value="">Select…</option>
            {f.options.map(o => <option key={o[0]} value={o[0]}>{o[1]}</option>)}
          </select> : <input
            value={data[f.key]}
            type={f.type || 'text'}
            step={f.step || undefined}
            min={f.min}
            max={f.max}
            required={!f.optional}
            onChange={e => setData({
              ...data,
              [f.key]: e.target.value
            })}
          />}
        </label>)}
        <div className="modal-actions">
          <Action onClick={onClose}>Cancel</Action>
          <button className="btn btn-primary" disabled={busy}>
            {busy ? 'Saving…' : spec.submitText || 'Save'}
          </button>
        </div>
      </form>
    </section>
  </div>;
}

// Form field builders
const field = (key, label, type = 'text', extra = {}) => ({
  key,
  label,
  type,
  ...extra
});
const textArea = (key, label, initial = '') => field(key, label, 'textarea', {
  initial
});
const decimalField = (key, label, initial = '', step = '0.01') => field(key, label, 'number', {
  initial,
  min: 0,
  step
});
const pick = (key, label, options, asNumber = true) => field(key, label, 'select', {
  options,
  asNumber
});
const dayField = (key, label, initial = day()) => field(key, label, 'date', {
  initial
});

// Project and crop listing cards
function ProjectCard({
  p,
  onOpen,
  action
}) {
  const progress = Math.min(100, 100 * Number(p.funded_amount) / Number(p.funding_target || 1));
  const [badImage, setBad] = useState(false);
  useEffect(() => setBad(false), [p.cover_image]);
  return <article className="project-card">
    <div className={`project-cover ${p.title.toLowerCase().includes('rice') ? 'rice' : p.title.toLowerCase().includes('potato') ? 'potato' : ''}`}>
      {p.cover_image && !badImage ? <img
        src={projectImageSource(p.cover_image)}
        referrerPolicy="no-referrer"
        alt={p.title}
        onError={() => setBad(true)}
      /> : <div className="cover-icon">
        <Sprout size={43} strokeWidth={1.2} />
      </div>}
      <Badge value={p.status} />
    </div>
    <div className="project-card-body">
      <div className="tiny-location">
        <MapPin size={14} />
        {p.land?.location}
      </div>
      <h3>{p.title}</h3>
      <p className="project-description">{p.description}</p>
      <div className="fund-row">
        <strong>
          {cash(p.funded_amount)}
        </strong>
        <small>of {cash(p.funding_target)}</small>
      </div>
      <div className="progress-track">
        <div
          style={{
            width: `${progress}%`
          }}
        />
      </div>
      <div className="fund-row bottom">
        <small>{Math.round(progress)}% funded</small>
        <small>
          {p.farmer_name?.replace(' (Demo)', '')}
        </small>
      </div>
      <footer>
        <Action
          onClick={() => onOpen(p.id)}
        >View project <ArrowUpRight size={15} /></Action>
        {action}
      </footer>
    </div>
  </article>;
}
function ListingCard({
  l,
  action
}) {
  return <article className="listing-card">
    <div className="listing-icon">
      <ShoppingBasket size={30} strokeWidth={1.5} />
    </div>
    <div className="listing-info">
      <Badge value={l.status} />
      <h3>{l.crop_name}</h3>
      <p>{l.farmer_name?.replace(' (Demo)', '')} · {l.project_title}</p>
      <div className="price-line">
        <strong>
          {cash(l.price_per_kg)}
          <small>/kg</small>
        </strong>
        <span>{qty(l.available_quantity)} kg available</span>
      </div>
      {action}
    </div>
  </article>;
}

// Dashboard overview
function Overview({
  user,
  version,
  go,
  openProject
}) {
  const role = user.role;
  const paths = role === 'farmer' ? {
    projects: 'projects/?mine=1',
    investments: 'investments/',
    orders: 'orders/'
  } : role === 'investor' ? {
    projects: 'projects/',
    portfolio: 'portfolio/',
    watchlist: 'watchlist/'
  } : {
    listings: 'listings/',
    orders: 'orders/'
  };
  const state = useLoad(paths, version);
  return <>
    <div className="welcome-banner">
      <div>
        <div className="welcome-label"><Sprout size={17} /> YOUR AGRIVEST WORKSPACE</div>
        <h1>Good to see you,<br />{name(user).split(' ')[0]}.</h1>
        <p>
          {role === 'farmer' ? 'Manage crops, funding and farm operations in one place.' : role === 'investor' ? 'Find opportunities and track the impact of your investments.' : 'Discover fresh produce and manage your purchases.'}
        </p>
        <Action
          primary
          onClick={() => go(role === 'buyer' ? 'market' : 'projects')}
        >
          {role === 'farmer' ? 'Manage projects' : role === 'investor' ? 'Explore projects' : 'Explore marketplace'}
          <ChevronRight size={17} />
        </Action>
      </div>
      <div className="welcome-art">
        <Sprout size={120} strokeWidth={1} />
      </div>
    </div>
    <Load state={state}>
      {d => <>
        {role === 'farmer' ? <div className="stat-grid">
          <Stat
            label="My projects"
            value={d.projects.projects.length}
            icon={FolderOpen}
          />
          <Stat
            label="Funding received"
            value={cash(d.projects.projects.reduce((s, p) => s + Number(p.funded_amount), 0))}
            icon={Wallet}
          />
          <Stat
            label="Pending investments"
            value={d.investments.investments.filter(x => x.status === 'Pending').length}
            icon={Clock3}
          />
          <Stat
            label="Crop orders"
            value={d.orders.orders.length}
            icon={PackageCheck}
          />
        </div> : role === 'investor' ? <div className="stat-grid">
          <Stat
            label="Invested capital"
            value={cash(d.portfolio.total_committed)}
            icon={Wallet}
          />
          <Stat
            label="Profit received"
            value={cash(d.portfolio.total_profit_received)}
            icon={ChartNoAxesCombined}
          />
          <Stat
            label="Pending investments"
            value={cash(d.portfolio.pending_amount)}
            icon={Clock3}
          />
          <Stat
            label="Saved projects"
            value={d.watchlist.watchlist.length}
            icon={Bookmark}
          />
        </div> : <div className="stat-grid buyer">
          <Stat
            label="Available crops"
            value={d.listings.listings.length}
            icon={ShoppingBasket}
          />
          <Stat
            label="My orders"
            value={d.orders.orders.length}
            icon={PackageCheck}
          />
          <Stat
            label="Pending orders"
            value={d.orders.orders.filter(x => x.status === 'Pending').length}
            icon={Clock3}
          />
        </div>}
        {role !== 'buyer' ? <Panel
          title={role === 'farmer' ? 'Your projects' : 'Explore new opportunities'}
          action={<Action
            onClick={() => go('projects')}
          >View all <ChevronRight size={15} /></Action>}
        >
          <div className="card-grid">
            {d.projects.projects.slice(0, 3).map(p => <ProjectCard
              key={p.id}
              p={p}
              onOpen={openProject}
            />)}
          </div>
          {!d.projects.projects.length && <Empty text="No projects yet." />}
        </Panel> : <Panel title="Available crops" action={<Action
          onClick={() => go('market')}
        >View all <ChevronRight size={16} /></Action>}>
          <div className="listing-grid">
            {d.listings.listings.slice(0, 4).map(l => <ListingCard
              key={l.id}
              l={l}
              action={<Action
                primary
                onClick={() => go('market')}
              >Shop now</Action>}
            />)}
          </div>
        </Panel>}
      </>}
    </Load>
  </>;
}

// F1 and F8 — Project management, discovery and bookmarking
function Projects({
  user,
  version,
  modal,
  act,
  selected,
  setSelected,
  go
}) {
  const farmer = user.role === 'farmer';
  const [search, setSearch] = useState(''),
    [status, setStatus] = useState('');
  const state = useLoad({
    projects: `projects/?${new URLSearchParams({
      ...(farmer ? {
        mine: '1'
      } : {}),
      q: search,
      ...(status ? {
        status
      } : {})
    })}`,
    ...(farmer ? {
      lands: 'farmlands/'
    } : {})
  }, version);
  const detail = useLoad(selected ? {
    project: `projects/${selected}/`
  } : {}, version);
  function createLand() {
    modal({
      title: 'Add farmland',
      fields: [field('location', 'Location'), decimalField('area', 'Area (acres)', '', '0.001')],
      submit: v => api('farmlands/', {
        method: 'POST',
        body: v
      })
    });
  }
  function createProject(lands) {
    if (!lands.length) {
      createLand();
      return;
    }
    modal({
      title: 'Create agricultural project',
      fields: [
        pick('land_id', 'Farmland', lands.map(l => [l.id, `${l.location} · ${l.area} acres`])),
        field('title', 'Project title'),
        textArea('description', 'Description'),
        decimalField('funding_target', 'Funding target (BDT)'),
        decimalField('projected_profit', 'Projected profit (BDT)'),
        dayField('start_date', 'Start date'),
        dayField('end_date', 'End date'),
        field('image_url', 'Image URL or Google Drive link (optional)', 'url', { optional: true }),
        field('image_caption', 'Image caption (optional)', 'text', { optional: true })
      ],
      submit: async v => {
        const { image_url, image_caption, ...project } = v;
        let r = await api('projects/', {
          method: 'POST',
          body: {
            ...project,
            images: image_url ? [{ image_url, caption: image_caption }] : []
          }
        });
        setSelected(r.project.id);
      }
    });
  }
  function resource(id) {
    modal({
      title: 'Add resource request',
      fields: [field('resource_type', 'Resource'), decimalField('quantity', 'Quantity', '', '0.001'), decimalField('estimated_cost', 'Estimated cost (BDT)')],
      submit: v => api(`projects/${id}/resources/`, {
        method: 'POST',
        body: v
      })
    });
  }
  function addImage(id) {
    modal({
      title: 'Add project image',
      description: 'Paste a direct image URL or a Google Drive file link. In Drive, set General access to Anyone with the link (Viewer).',
      fields: [
        field('image_url', 'Image URL or Google Drive link', 'url'),
        field('caption', 'Caption (optional)', 'text', { optional: true })
      ],
      submit: v => api(`projects/${id}/images/`, {
        method: 'POST',
        body: v
      })
    });
  }
  function invest(p) {
    modal({
      title: `Invest in ${p.title}`,
      description: `Remaining funding: ${cash(p.remaining_funding)}. This records a simulated investment.`,
      fields: [decimalField('amount', 'Amount (BDT)')],
      submit: v => api('investments/', {
        method: 'POST',
        body: {
          ...v,
          project_id: p.id
        }
      })
    });
  }
  if (selected) return <>
    <Action
      onClick={() => setSelected(null)}
    >← All projects</Action>
    <Load state={detail}>
      {({
        project: {
          project: p
        }
      }) => <>
        <PageTitle
          title={p.title}
          description={`${p.land.location} · ${p.farmer_name}`}
          action={<Badge value={p.status} />}
        />
        <div className="stat-grid">
          <Stat
            label="Funding target"
            value={cash(p.funding_target)}
            icon={Wallet}
          />
          <Stat
            label="Raised"
            value={cash(p.funded_amount)}
            icon={Landmark}
          />
          <Stat
            label="Remaining"
            value={cash(p.remaining_funding)}
            icon={Clock3}
          />
          <Stat
            label="Projected profit"
            value={cash(p.projected_profit)}
            icon={ChartNoAxesCombined}
          />
        </div>
        <Panel title="Project overview">
          <p className="body-copy">{p.description}</p>
          <div className="detail-pairs">
            <span>Start: <strong>
              {date(p.start_date)}
            </strong></span>
            <span>End: <strong>
              {date(p.end_date)}
            </strong></span>
            <span>Land: <strong>{p.land.area} acres</strong></span>
          </div>
          <div className="actions-row">
            {farmer ? <>
              <Action
                onClick={() => modal({
                  title: 'Edit project',
                  fields: [field('title', 'Title', 'text', {
                    initial: p.title
                  }), textArea('description', 'Description', p.description)],
                  submit: v => api(`projects/${p.id}/`, {
                    method: 'PATCH',
                    body: v
                  })
                })}
              >Edit details</Action>
              <Action
                primary
                onClick={() => go('farm')}
              >Farm management</Action>
            </> : <>
              <Action
                primary
                disabled={p.status !== 'Seeking Funding'}
                onClick={() => invest(p)}
              >Invest</Action>
              <Action
                disabled={p.status !== 'Seeking Funding'}
                onClick={() => act(() => api('negotiations/', {
                  method: 'POST',
                  body: {
                    project_id: p.id
                  }
                }), 'Negotiation started.')}
              >Start negotiation</Action>
              <Action
                onClick={() => act(() => api('watchlist/', {
                  method: 'POST',
                  body: {
                    project_id: p.id
                  }
                }), 'Project saved.')}
              > <Bookmark size={15} />Save</Action>
              <Action
                onClick={() => act(() => api('conversations/', {
                  method: 'POST',
                  body: {
                    participant_id: p.farmer_id
                  }
                }), 'Conversation created.', () => go('messages'))}
              ><MessageSquare size={15} />Message farmer</Action>
            </>}
          </div>
        </Panel>
        <Panel
          title="Project images"
          action={farmer && p.farmer_id === user.id && p.status !== 'Completed' ? <Action
            onClick={() => addImage(p.id)}
          ><Plus size={16} /> Add image</Action> : null}
        >
          {p.images?.length ? <div className="project-image-grid">
            {p.images.map(photo => <ProjectPhoto key={photo.image_no} photo={photo} />)}
          </div> : <Empty text="No project images yet." />}
        </Panel>
        <Panel
          title="Resource requests"
          action={farmer && p.status !== 'Completed' ? <Action
            onClick={() => resource(p.id)}
          ><Plus size={16} /> Add resource</Action> : null}
        >
          <Table headers={['Resource', 'Quantity', 'Estimated cost']} rows={p.resources.map(r => [r.resource_type, qty(r.quantity), cash(r.estimated_cost)])} />
        </Panel>
      </>}
    </Load>
  </>;
  return <>
    <PageTitle
      title={farmer ? 'My agricultural projects' : 'Discover projects'}
      description={farmer ? 'Create and manage agricultural projects and land.' : 'Explore agricultural funding opportunities.'}
      action={farmer ? <Action onClick={createLand}><Plus size={16} /> Add farmland</Action> : null}
    />
    <Load state={state}>
      {d => <>
        {farmer && <Panel title="Farmland" action={<Action
          primary
          onClick={() => createProject(d.lands.farmlands)}
        ><Plus size={16} /> Create project</Action>}>
          <div className="farmland-row">
            {d.lands.farmlands.map(l => <div key={l.id}>
              <MapPin size={18} />
              <strong>{l.location}</strong>
              <span>{l.area} acres</span>
            </div>)}
          </div>
        </Panel>}
        <div className="filters">
          <div className="search-box">
            <Search size={18} />
            <input
              placeholder="Search projects or locations"
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>
          <select
            value={status}
            onChange={e => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {['Seeking Funding', 'Funded', 'In Progress', 'Completed'].map(s => <option key={s}>{s}</option>)}
          </select>
        </div>
        <div className="card-grid">
          {d.projects.projects.map(p => <ProjectCard
            key={p.id}
            p={p}
            onOpen={setSelected}
            action={!farmer ? <button
              className="icon-btn"
              aria-label="Save project"
              onClick={() => act(() => api('watchlist/', {
                method: 'POST',
                body: {
                  project_id: p.id
                }
              }), 'Project saved.')}
            >
              <Bookmark size={19} />
            </button> : null}
          />)}
        </div>
        {!d.projects.projects.length && <Empty text="No matching projects." />}
      </>}
    </Load>
  </>;
}

// F2 — Investment management and portfolio
function Investments({
  user,
  version,
  modal,
  act
}) {
  const farmer = user.role === 'farmer',
    state = useLoad(farmer ? {
      investments: 'investments/'
    } : {
      portfolio: 'portfolio/'
    }, version);
  const [chosen, setChosen] = useState(null);
  const details = useLoad(chosen ? {
    distribution: `investments/${chosen.id}/distributions/`
  } : {}, version);
  function review(row) {
    modal({
      title: 'Review investment participant',
      fields: [field('rating', 'Rating (1–5)', 'number', {
        min: 1,
        max: 5,
        step: 1,
        asNumber: true,
        initial: 5
      }), field('comment', 'Comment', 'textarea', {
        optional: true
      })],
      submit: v => api('reviews/', {
        method: 'POST',
        body: {
          ...v,
          investment_id: row.id
        }
      })
    });
  }
  return <>
    <PageTitle
      title={farmer ? 'Received investments' : 'Investment portfolio'}
      description="Track funding status and recorded returns."
    />
    <Load state={state}>
      {d => {
        const rows = farmer ? d.investments.investments : d.portfolio.investments;
        return <>
          {!farmer && <div className="stat-grid buyer">
            <Stat
              label="Capital committed"
              value={cash(d.portfolio.total_committed)}
              icon={Wallet}
            />
            <Stat
              label="Pending"
              value={cash(d.portfolio.pending_amount)}
              icon={Clock3}
            />
            <Stat
              label="Profit received"
              value={cash(d.portfolio.total_profit_received)}
              icon={ChartNoAxesCombined}
            />
          </div>}
          <Panel title="Investments">
            <Table headers={['Project', farmer ? 'Investor' : 'Investment', 'Amount', 'Status', 'Actions']} rows={rows.map(r => [r.project_title, farmer ? r.investor_name : date(r.investment_date), cash(r.amount), <Badge value={r.status} />, <div className="actions-row">
              {farmer && r.status === 'Pending' && <>
                <Action
                  primary
                  onClick={() => act(() => api(`investments/${r.id}/decision/`, {
                    method: 'POST',
                    body: {
                      decision: 'confirm'
                    }
                  }), 'Investment confirmed.')}
                >Confirm</Action>
                <Action
                  onClick={() => act(() => api(`investments/${r.id}/decision/`, {
                    method: 'POST',
                    body: {
                      decision: 'reject'
                    }
                  }), 'Investment rejected.')}
                >Reject</Action>
              </>}
              <Action
                onClick={() => setChosen(r)}
              >Returns</Action>
              {r.status === 'Completed' && <Action
                onClick={() => review(r)}
              ><Star size={15} />Review</Action>}
              {farmer && <Action
                onClick={() => act(() => api('conversations/', {
                  method: 'POST',
                  body: {
                    participant_id: r.investor_id
                  }
                }), 'Conversation ready.')}
              >Message</Action>}
            </div>])} />
          </Panel>
        </>;
      }}
    </Load>
    {chosen && <Panel
      title={`Distributions · ${chosen.project_title}`}
      action={farmer && chosen.status === 'Completed' ? <Action
        primary
        onClick={() => modal({
          title: 'Record profit distribution',
          fields: [decimalField('profit_amount', 'Profit amount (BDT)')],
          submit: v => api(`investments/${chosen.id}/distributions/`, {
            method: 'POST',
            body: v
          })
        })}
      >Record payout</Action> : null}
    >
      <Load state={details}>
        {d => <Table headers={['No.', 'Recorded profit', 'Date']} rows={d.distribution.distributions.map(r => [r.distribution_no, cash(r.profit_amount), date(r.distribution_date)])} />}
      </Load>
    </Panel>}
  </>;
}

// F3 — Negotiations and offers
function Negotiations({
  user,
  version,
  modal,
  act
}) {
  const state = useLoad({
    negotiations: 'negotiations/'
  }, version);
  const [selected, setSelected] = useState(null);
  return <>
    <PageTitle title="Negotiations" description="Discuss funding terms, submit offers and record agreements." />
    <Load state={state}>
      {d => <div className="split-layout">
        <Panel title="Negotiations">
          {d.negotiations.negotiations.map(n => <button
            className={`list-item ${selected === n.id ? 'selected' : ''}`}
            key={n.id}
            onClick={() => setSelected(n.id)}
          >
            <div>
              <strong>{n.project_title}</strong>
              <small>
                {user.role === 'farmer' ? n.investor_name : n.farmer_name}
              </small>
            </div>
            <Badge value={n.status} />
          </button>)}
          {!d.negotiations.negotiations.length && <Empty />}
        </Panel>
        <Panel title="Terms and offers">
          {(() => {
            let n = d.negotiations.negotiations.find(n => n.id === selected) || d.negotiations.negotiations[0];
            return n ? <>
              <h3 className="section-heading">{n.project_title}</h3>
              <div className="actions-row mb-3">
                {user.role === 'investor' && n.status === 'Open' && <Action
                  primary
                  onClick={() => modal({
                    title: 'Submit investment offer',
                    fields: [decimalField('investment_amount', 'Investment amount (BDT)'), decimalField('profit_share', 'Profit share (%)')],
                    submit: v => api(`negotiations/${n.id}/offers/`, {
                      method: 'POST',
                      body: v
                    })
                  })}
                ><Plus size={16} /> New offer</Action>}
              </div>
              <Table headers={['Offer', 'Amount', 'Profit share', 'Status', 'Actions']} rows={n.offers.map(o => [o.offer_no, cash(o.investment_amount), `${o.profit_share}%`, <Badge value={o.status} />, user.role === 'farmer' && o.status === 'Pending' ? <div className="actions-row">
                <Action
                  primary
                  onClick={() => modal({
                    title: 'Accept offer and record agreement',
                    fields: [textArea('investment_term', 'Agreement terms')],
                    submit: v => api(`negotiations/${n.id}/offers/${o.offer_no}/decision/`, {
                      method: 'POST',
                      body: {
                        ...v,
                        decision: 'accept'
                      }
                    })
                  })}
                >Accept</Action>
                <Action
                  onClick={() => act(() => api(`negotiations/${n.id}/offers/${o.offer_no}/decision/`, {
                    method: 'POST',
                    body: {
                      decision: 'reject'
                    }
                  }), 'Offer rejected.')}
                >Reject</Action>
              </div> : '—'])} />
              {n.agreement && <div className="agreement-box">
                <Check size={20} />
                <div>
                  <strong>Agreed terms · {n.agreement.profit_share}% profit share</strong>
                  <p>{n.agreement.investment_term}</p>
                </div>
              </div>}
            </> : <Empty text="Select a negotiation to see offers." />;
          })()}
        </Panel>
      </div>}
    </Load>
  </>;
}

// F4 — Farmer–investor messages
function Messages({
  user,
  version,
  modal,
  act
}) {
  const state = useLoad({
    conversations: 'conversations/'
  }, version);
  const [selected, setSelected] = useState(null),
    [message, setMessage] = useState('');
  const thread = useLoad(selected ? {
    thread: `conversations/${selected}/messages/`
  } : {}, version);
  return <>
    <PageTitle
      title="Messages"
      description="Private conversations between farmers and investors."
      action={<Action
        onClick={() => modal({
          title: 'Start conversation',
          fields: [field('participant_id', `${user.role === 'farmer' ? 'Investor' : 'Farmer'} user ID`, 'number', {
            min: 1,
            asNumber: true
          })],
          submit: async v => {
            const r = await api('conversations/', {
              method: 'POST',
              body: v
            });
            setSelected(r.conversation.id);
          }
        })}
      ><Plus size={16} /> New conversation</Action>}
    />
    <div className="split-layout chat-layout">
      <Panel title="Inbox">
        <Load state={state}>
          {d => <>
            {d.conversations.conversations.map(c => <button
              key={c.id}
              onClick={() => {
                setSelected(c.id);
                if (c.unread_count) act(() => api(`conversations/${c.id}/read/`, {
                  method: 'POST',
                  body: {}
                }), '', null);
              }}
              className={`list-item ${selected === c.id ? 'selected' : ''}`}
            >
              <div>
                <strong>
                  {user.role === 'farmer' ? c.investor_name : c.farmer_name}
                </strong>
                <small>
                  {c.last_message?.message_text || 'No messages yet'}
                </small>
              </div>
              {c.unread_count > 0 && <span className="unread">{c.unread_count}</span>}
            </button>)}
            {!d.conversations.conversations.length && <Empty />}
          </>}
        </Load>
      </Panel>
      <Panel title="Conversation">
        {selected ? <Load state={thread}>
          {d => <>
            <div className="chat-thread">
              {d.thread.messages.length ? d.thread.messages.map(msg => <div key={msg.message_no} className={`bubble ${msg.sender_id === user.id ? 'mine' : ''}`}>
                <p>{msg.message_text}</p>
                <small>{date(msg.sent_at)} {msg.sender_id === user.id && msg.read_status ? ' · Read' : ''}</small>
              </div>) : <Empty text="Start the conversation." />}
            </div>
            <form
              className="message-input"
              onSubmit={e => {
                e.preventDefault();
                if (message.trim()) act(() => api(`conversations/${selected}/messages/`, {
                  method: 'POST',
                  body: {
                    message_text: message
                  }
                }), '', () => setMessage(''));
              }}
            >
              <input
                value={message}
                onChange={e => setMessage(e.target.value)}
                placeholder="Write a message…"
                required
              />
              <button className="btn btn-primary">
                <Send size={18} />
              </button>
            </form>
            <Action
              onClick={() => act(() => api(`conversations/${selected}/read/`, {
                method: 'POST',
                body: {}
              }), 'Messages marked as read.')}
            >Mark as read</Action>
          </>}
        </Load> : <Empty text="Choose a conversation." />}
      </Panel>
    </div>
  </>;
}

// F5 and F6 — Farm management and profit distribution
function Farm({
  version,
  modal,
  act
}) {
  const state = useLoad({
    projects: 'projects/?mine=1',
    records: 'farm-records/'
  }, version);
  const [selected, setSelected] = useState(null);
  const detail = useLoad(selected ? {
    management: `projects/${selected}/management/`
  } : {}, version);
  function record() {
    modal({
      title: 'Add historical farm record',
      fields: [
        field('crop', 'Crop'),
        field('season_year', 'Season and year'),
        decimalField('expenses', 'Expenses (BDT)'),
        decimalField('revenue', 'Revenue (BDT)')
      ],
      submit: v => api('farm-records/', {
        method: 'POST',
        body: v
      })
    });
  }
  const add = (kind, title, fields) => modal({
    title,
    fields,
    submit: v => api(`projects/${selected}/${kind}/`, {
      method: 'POST',
      body: v
    })
  });
  return <>
    <PageTitle title="Farm management" description="Monitor progress, track costs and record farm revenue." />
    <Load state={state}>
      {d => <>
        <Panel title="Project operations">
          <div className="project-picker">
            <label>Choose project</label>
            <select
              value={selected || ''}
              onChange={e => setSelected(Number(e.target.value) || null)}
            >
              <option value="">Select a project…</option>
              {d.projects.projects.map(p => <option value={p.id} key={p.id}>{p.title} · {p.status}</option>)}
            </select>
          </div>
          {selected ? <Load state={detail}>
            {({
              management: m
            }) => <>
              <div className="actions-row mt-4">
                <Badge value={m.status} />
                {m.status === 'Funded' && <Action
                  primary
                  onClick={() => act(() => api(`projects/${selected}/status/`, {
                    method: 'POST',
                    body: {
                      status: 'In Progress'
                    }
                  }), 'Project started.')}
                >Start project</Action>}
                {m.status === 'In Progress' && <>
                  <Action
                    onClick={() => add('expenses', 'Record expense', [field('category', 'Expense category'), decimalField('amount', 'Amount (BDT)'), dayField('expense_date', 'Expense date')])}
                  >+ Expense</Action>
                  <Action
                    onClick={() => add('progress', 'Add progress update', [textArea('description', 'Update description'), decimalField('progress_percent', 'Progress (%)')])}
                  >+ Progress</Action>
                  <Action
                    primary
                    onClick={() => act(() => api(`projects/${selected}/status/`, {
                      method: 'POST',
                      body: {
                        status: 'Completed'
                      }
                    }), 'Project completed.')}
                  >Complete project</Action>
                </>}
                {['In Progress', 'Completed'].includes(m.status) && <Action
                  onClick={() => add('sales', 'Record direct sale', [decimalField('revenue_amount', 'Revenue (BDT)'), dayField('sale_date', 'Sale date')])}
                >+ Direct sale</Action>}
              </div>
              <div className="stat-grid mt-4">
                <Stat
                  label="Expenses"
                  value={cash(m.finance.expenses)}
                  icon={Wallet}
                />
                <Stat
                  label="Sales revenue"
                  value={cash(m.finance.revenue)}
                  icon={ShoppingBasket}
                />
                <Stat
                  label="Net profit"
                  value={cash(m.finance.net_profit)}
                  icon={ChartNoAxesCombined}
                />
                <Stat
                  label="Distributed"
                  value={cash(m.finance.distributed_profit)}
                  icon={Landmark}
                />
              </div>
              <div className="section-heading mt-6">Latest progress</div>
              {m.progress.length ? <>
                <div className="progress-track large">
                  <div
                    style={{
                      width: `${m.progress.at(-1).progress_percent}%`
                    }}
                  />
                </div>
                <p className="body-copy">{m.progress.at(-1).progress_percent}% complete · {m.progress.at(-1).description}</p>
              </> : <Empty text="No progress updates yet." />}
              <div className="section-heading mt-5">Progress history</div>
              <Table headers={['Date', 'Description', 'Progress']} rows={m.progress.map(r => [date(r.update_date), r.description, `${r.progress_percent}%`])} />
              <div className="section-heading mt-5">Expenses</div>
              <Table headers={['Category', 'Date', 'Amount']} rows={m.expenses.map(r => [r.category, date(r.expense_date), cash(r.amount)])} />
              <div className="section-heading mt-5">Sales</div>
              <Table headers={['Date', 'Source', 'Revenue']} rows={m.sales.map(r => [date(r.sale_date), r.order_id ? `Order #${r.order_id}` : 'Direct sale', cash(r.revenue_amount)])} />
            </>}
          </Load> : <Empty text="Select a project to manage its operations." />}
        </Panel>
        <Panel title="Historical farming records" action={<Action primary onClick={record}><Plus size={16} /> Add record</Action>}>
          <Table headers={['Crop', 'Season', 'Expenses', 'Revenue', 'Profit']} rows={d.records.records.map(r => [r.crop, r.season_year, cash(r.expenses), cash(r.revenue), cash(r.profit)])} />
        </Panel>
      </>}
    </Load>
  </>;
}

// F8 — Investor watchlist (load and remove saved projects)
function Watchlist({
  version,
  act,
  openProject
}) {
  const state = useLoad({
    watchlist: 'watchlist/'
  }, version);
  return <>
    <PageTitle title="My watchlist" description="Keep track of projects you want to revisit." />
    <Load state={state}>
      {d => <>
        <div className="card-grid">
          {d.watchlist.watchlist.map(r => <ProjectCard
            key={r.project.id}
            p={r.project}
            onOpen={openProject}
            action={<Action
              onClick={() => act(() => api(`watchlist/${r.project.id}/`, {
                method: 'DELETE'
              }), 'Removed from watchlist.')}
            >Remove</Action>}
          />)}
        </div>
        {!d.watchlist.watchlist.length && <Empty text="Save projects from the discovery page." />}
      </>}
    </Load>
  </>;
}

// F7 — Reviews
function Reviews({
  user,
  version
}) {
  const [userId, setUserId] = useState(''),
    [query, setQuery] = useState(user.id);
  const state = useLoad({
    reviews: `reviews/?user_id=${query}`
  }, version);
  return <>
    <PageTitle title="Ratings and reviews" description="Read feedback from completed investment participants." />
    <form
      className="filters"
      onSubmit={e => {
        e.preventDefault();
        setQuery(Number(userId) || user.id);
      }}
    >
      <div className="search-box">
        <Search size={18} />
        <input
          type="number"
          min="1"
          value={userId}
          onChange={e => setUserId(e.target.value)}
          placeholder="Search by user ID"
        />
      </div>
      <button className="btn btn-primary">View reviews</button>
      <Action
        onClick={() => {
          setQuery(user.id);
          setUserId('');
        }}
      >My reviews</Action>
    </form>
    <Load state={state}>
      {d => <>
        <div className="stat-grid buyer">
          <Stat
            label="Average rating"
            value={d.reviews.average_rating == null ? '—' : `${Number(d.reviews.average_rating).toFixed(1)} / 5`}
            icon={Star}
          />
          <Stat
            label="Reviews received"
            value={d.reviews.review_count}
            icon={MessageSquare}
          />
        </div>
        <Panel title="Feedback">
          {d.reviews.reviews.length ? d.reviews.reviews.map(r => <div className="review-row" key={r.id}>
            <div className="avatar">
              <UserRound size={20} />
            </div>
            <div>
              <strong>{r.reviewer_name}</strong>
              <div className="stars">
                {'★'.repeat(r.rating)}
                {'☆'.repeat(5 - r.rating)}
              </div>
              <p>
                {r.comment || 'No comment.'}
              </p>
              <small>
                {date(r.review_date)}
              </small>
            </div>
          </div>) : <Empty text="No reviews yet." />}
        </Panel>
      </>}
    </Load>
  </>;
}

// F9 — Crop marketplace
function Market({
  user,
  version,
  modal,
  act,
  go
}) {
  const farmer = user.role === 'farmer';
  const [search, setSearch] = useState(''),
    [cart, setCart] = useState([]);
  const state = useLoad({
    listings: `listings/?${new URLSearchParams({
      ...(farmer ? {
        mine: '1'
      } : {}),
      q: search
    })}`,
    ...(farmer ? {
      projects: 'projects/?mine=1'
    } : {})
  }, version);
  function newListing(projects) {
    modal({
      title: 'Publish crop listing',
      fields: [
        pick('project_id', 'Agricultural project', projects.filter(p => ['In Progress', 'Completed'].includes(p.status)).map(p => [p.id, p.title])),
        field('crop_name', 'Crop name'),
        decimalField('price_per_kg', 'Price per kg (BDT)'),
        decimalField('available_quantity', 'Available quantity (kg)', '', '0.001')
      ],
      submit: v => api('listings/', {
        method: 'POST',
        body: v
      })
    });
  }
  function edit(l) {
    modal({
      title: 'Edit crop listing',
      fields: [field('crop_name', 'Crop name', 'text', {
        initial: l.crop_name
      }), decimalField('price_per_kg', 'Price per kg (BDT)', l.price_per_kg), decimalField('available_quantity', 'Available quantity (kg)', l.available_quantity, '0.001')],
      submit: v => api(`listings/${l.id}/`, {
        method: 'PATCH',
        body: v
      })
    });
  }
  function add(l) {
    modal({
      title: `Add ${l.crop_name} to your cart`,
      description: `${cash(l.price_per_kg)}/kg · ${l.available_quantity} kg available. Orders must be from one farmer.`,
      fields: [decimalField('quantity', 'Quantity (kg)', '1', '0.001')],
      submit: v => {
        const q = Number(v.quantity);
        if (!q || q > Number(l.available_quantity)) throw new Error('Enter a quantity within available stock.');
        if (cart.length && cart.some(x => x.farmer_id !== l.farmer_id)) throw new Error('Order crops from one farmer at a time. Checkout or clear your cart.');
        setCart(old => [...old.filter(x => x.id !== l.id), {
          ...l,
          quantity: v.quantity
        }]);
        return Promise.resolve();
      },
      success: 'Added to cart.'
    });
  }
  return <>
    <PageTitle
      title={farmer ? 'Crop listings' : 'Crop marketplace'}
      description={farmer ? 'Publish and maintain your available harvest.' : 'Browse crops directly from farmers.'}
    />
    <Load state={state}>
      {d => <>
        <div className="filters">
          <div className="search-box">
            <Search size={18} />
            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search crops or farms"
            />
          </div>
          {farmer && <Action
            primary
            onClick={() => newListing(d.projects.projects)}
          ><Plus size={16} /> Publish listing</Action>}
        </div>
        {!farmer && cart.length > 0 && <Panel title={`Your cart (${cart.length})`} action={<Action
          onClick={() => setCart([])}
        >Clear cart</Action>}>
          <Table headers={['Crop', 'Quantity', 'Subtotal', '']} rows={cart.map(l => [l.crop_name, `${l.quantity} kg`, cash(Number(l.quantity) * Number(l.price_per_kg)), <Action
            onClick={() => setCart(old => old.filter(x => x.id !== l.id))}
          >Remove</Action>])} />
          <div className="cart-total">
            <strong>Estimated total: {cash(cart.reduce((s, l) => s + Number(l.quantity) * Number(l.price_per_kg), 0))}</strong>
            <Action
              primary
              onClick={() => act(() => api('orders/', {
                method: 'POST',
                body: {
                  items: cart.map(l => ({
                    listing_id: l.id,
                    quantity: l.quantity
                  }))
                }
              }), 'Order placed.', () => {
                setCart([]);
                go('orders');
              })}
            >Place order <ChevronRight size={16} /></Action>
          </div>
        </Panel>}
        <div className="listing-grid">
          {d.listings.listings.map(l => <ListingCard
            l={l}
            key={l.id}
            action={<div className="actions-row mt-3">
              {farmer ? <>
                <Action
                  onClick={() => edit(l)}
                >Edit stock & price</Action>
                <Action
                  onClick={() => act(() => api(`listings/${l.id}/`, {
                    method: 'PATCH',
                    body: {
                      visible: l.status === 'Hidden'
                    }
                  }), 'Listing updated.')}
                >
                  {l.status === 'Hidden' ? 'Show' : 'Hide'}
                </Action>
              </> : <Action
                primary
                onClick={() => add(l)}
              ><Plus size={16} /> Add to cart</Action>}
            </div>}
          />)}
        </div>
        {!d.listings.listings.length && <Empty text="No matching crop listings." />}
      </>}
    </Load>
  </>;
}

// F9 — Orders and fulfillment
function Orders({
  user,
  version,
  act
}) {
  const state = useLoad({
    orders: 'orders/'
  }, version);
  const [selected, setSelected] = useState(null);
  const detail = useLoad(selected ? {
    order: `orders/${selected}/`
  } : {}, version);
  function decision(id, d) {
    act(() => api(`orders/${id}/decision/`, {
      method: 'POST',
      body: {
        decision: d
      }
    }), `Order ${d === 'confirm' ? 'confirmed' : d === 'complete' ? 'completed' : 'cancelled'}.`);
  }
  return <>
    <PageTitle
      title={user.role === 'farmer' ? 'Received crop orders' : 'My orders'}
      description="Track purchases and their fulfillment status."
    />
    <Load state={state}>
      {d => <Panel title="Orders">
        <Table headers={['Order', 'Date', user.role === 'farmer' ? 'Buyer' : 'Items', 'Total', 'Status', 'Actions']} rows={d.orders.orders.map(o => [`#${o.id}`, date(o.order_date), user.role === 'farmer' ? o.buyer_name : o.items.length, cash(o.total_amount), <Badge value={o.status} />, <Action
          onClick={() => setSelected(o.id)}
        >Details <ChevronRight size={15} /></Action>])} />
      </Panel>}
    </Load>
    {selected && <Load state={detail}>
      {({
        order: {
          order: o
        }
      }) => <Panel title={`Order #${o.id}`} action={<Badge value={o.status} />}>
        <Table headers={['Crop', 'Quantity (kg)', 'Unit price', 'Subtotal']} rows={o.items.map(i => [i.crop_name, qty(i.quantity), cash(i.unit_price), cash(i.subtotal)])} />
        <div className="cart-total">
          <strong>Total: {cash(o.total_amount)}</strong>
          <div className="actions-row">
            {user.role === 'farmer' && o.status === 'Pending' && <Action
              primary
              onClick={() => decision(o.id, 'confirm')}
            >Confirm order</Action>}
            {user.role === 'farmer' && o.status === 'Confirmed' && <Action
              primary
              onClick={() => decision(o.id, 'complete')}
            >Complete order</Action>}
            {(o.status === 'Pending' || user.role === 'farmer' && o.status === 'Confirmed') && <Action
              onClick={() => decision(o.id, 'cancel')}
            >Cancel order</Action>}
          </div>
        </div>
      </Panel>}
    </Load>}
  </>;
}

// Dashboard navigation, page rendering and action feedback
export default function Dashboard({
  user,
  onLogout
}) {
  const [section, setSection] = useState('overview'),
    [version, setVersion] = useState(0),
    [spec, setSpec] = useState(null),
    [toast, setToast] = useState(null),
    [project, setProject] = useState(null),
    [mobile, setMobile] = useState(false),
    [busy, setBusy] = useState(false);
  function go(s) {
    setSection(s);
    setMobile(false);
    if (s === 'projects') setProject(null);
  }
  function openProject(id) {
    setProject(id);
    setSection('projects');
    setMobile(false);
  }
  function done(msg) {
    setVersion(v => v + 1);
    if (msg) setToast({
      text: msg,
      error: false
    });
  }
  async function act(fn, msg, after) {
    if (busy) return;
    setBusy(true);
    try {
      await fn();
      done(msg);
      if (after) after();
    } catch (e) {
      setToast({
        text: e.message,
        error: true
      });
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    if (!toast) return;
    let t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);
  const common = {
    user,
    version,
    modal: setSpec,
    act,
    go,
    openProject
  };
  const title = nav[user.role].find(n => n[0] === section)?.[1];
  const page = {
    overview: <Overview {...common} />,
    projects: <Projects
      {...common}
      selected={project}
      setSelected={setProject}
    />,
    investments: <Investments {...common} />,
    negotiations: <Negotiations {...common} />,
    messages: <Messages {...common} />,
    farm: <Farm {...common} />,
    watchlist: <Watchlist {...common} />,
    reviews: <Reviews {...common} />,
    market: <Market {...common} />,
    orders: <Orders {...common} />
  }[section];
  return <div className="workspace"><aside className={`sidebar ${mobile ? 'open' : ''}`}>
    <div className="sidebar-brand">
      <span>
        <Sprout size={25} />
      </span>
      <strong>agri<span>vest.</span></strong>
    </div>
    <div className="sidebar-role">
      <span className="avatar">
        <UserRound size={19} />
      </span>
      <div>
        <strong>
          {name(user)}
        </strong>
        <small>
          {user.role[0].toUpperCase() + user.role.slice(1)}
        </small>
      </div>
    </div>
    <nav>
      {nav[user.role].map(([key, label, Icon]) => <button
        className={section === key ? 'nav-link active' : 'nav-link'}
        key={key}
        onClick={() => go(key)}
      >
        <Icon size={18} strokeWidth={1.8} />
        <span>{label}</span>
        {section === key && <ChevronRight size={15} />}
      </button>)}
    </nav>
    <div className="sidebar-bottom">
      <button onClick={onLogout}><LogOut size={18} /> Sign out</button>
    </div>
  </aside>{mobile && <div
    className="sidebar-scrim"
    onClick={() => setMobile(false)}
  />}<div className="work-main">
    <header className="topbar">
      <div className="flex items-center gap-3">
        <button
          className="menu-toggle"
          aria-label="Toggle navigation"
          onClick={() => setMobile(!mobile)}
        >
          <Menu size={23} />
        </button>
        <span className="breadcrumb">AgriVest <ChevronRight size={14} /> <strong>{title}</strong></span>
      </div>
      <div className="topbar-account">
        <span>
          {date(new Date())}
        </span>
        <div className="avatar">
          {name(user).slice(0, 1).toUpperCase()}
        </div>
      </div>
    </header>
    <main className="work-content" key={section}>
      {busy && <div className="busy-indicator">Saving…</div>}
      {page}
    </main>
  </div>{spec && <Modal
    spec={spec}
    onClose={() => setSpec(null)}
    onDone={done}
  />} {toast && <div role="status" className={`toast ${toast.error ? 'toast-error' : ''}`}>
    {toast.error ? <CircleAlert size={19} /> : <Check size={19} />}
    <span>{toast.text}</span>
    <button
      aria-label="Dismiss notification"
      onClick={() => setToast(null)}
    >
      <X size={17} />
    </button>
  </div>}</div>;
}

// Drive sharing URLs point to a viewer, so use its public thumbnail for display.
// Keep the original URL in the database.
function projectImageSource(url) {
  try {
    const link = new URL(url);
    if (link.hostname === 'drive.google.com') {
      const file = link.pathname.match(/^\/file\/d\/([A-Za-z0-9_-]+)/);
      const id = file?.[1] || link.searchParams.get('id');
      if (id && /^[A-Za-z0-9_-]+$/.test(id)) {
        const preview = new URL('https://drive.google.com/thumbnail');
        preview.searchParams.set('id', id);
        preview.searchParams.set('sz', 'w1200');
        const resourceKey = link.searchParams.get('resourcekey');
        if (resourceKey) preview.searchParams.set('resourcekey', resourceKey);
        return preview.href;
      }
    }
  } catch {
    // Relative URLs can be used by existing project records.
  }
  return url;
}

function ProjectPhoto({ photo }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [photo.image_url]);
  return <figure className="project-photo">
    {failed ? <div className="project-photo-fallback">
      <Image size={24} />
      <span>Image unavailable. Check sharing permissions or the link.</span>
    </div> : <img
      src={projectImageSource(photo.image_url)}
      alt={photo.caption || 'Project photo'}
      referrerPolicy="no-referrer"
      loading="lazy"
      onError={() => setFailed(true)}
    />}
    <figcaption>
      {photo.caption || 'Project photo'}
      <a href={photo.image_url} target="_blank" rel="noopener noreferrer">
        Open image <ArrowUpRight size={14} />
      </a>
    </figcaption>
  </figure>;
}
