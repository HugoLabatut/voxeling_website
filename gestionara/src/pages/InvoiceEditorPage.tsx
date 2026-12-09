/**
-> Gestionara - InvoiceEditorPage.tsx
-> Invoice editor: draft, issuing and follow-up
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Invoicing.css';
import { ArrowLeft, Ban, CheckCircle, FileMinus, FileText, Plus, RefreshCw, Save, Send, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import InvoicingRepository, { type Customer, type Invoice, type InvoiceAction, type InvoiceLine, type VatRate } from '../core/repositories/InvoicingRepository';
import { INVOICE_STATUS_LABELS, UNITS, VAT_RATES, emptyLine, formatDate, formatMoney, lineTotals, openDocument } from '../core/invoicing';
import { useTranslation } from '../core/i18n';

type Draft = {
    customer: number | null;
    issue_date: string;
    due_date: string;
    reason: string;
    lines: InvoiceLine[];
}

function toDraft(invoice: Invoice): Draft {
    return {
        customer: invoice.customer,
        issue_date: invoice.issue_date ?? '',
        due_date: invoice.due_date ?? '',
        reason: invoice.reason,
        lines: invoice.lines.map((line) => ({ ...line })),
    };
}

export default function InvoiceEditorPage() {
    const { t, locale } = useTranslation();
    const navigate = useNavigate();
    const { invoiceId } = useParams();
    const isNew = invoiceId === 'new';
    const [invoice, setInvoice] = useState<Invoice | null>(null);
    const [draft, setDraft] = useState<Draft | null>(isNew ? { customer: null, issue_date: '', due_date: '', reason: '', lines: [emptyLine()] } : null);
    const [customers, setCustomers] = useState<Customer[]>([]);
    const [vatExempt, setVatExempt] = useState(false);
    const [creditReason, setCreditReason] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        const repository = new InvoicingRepository();
        repository.getCustomers().then(setCustomers).catch(() => setCustomers([]));
        repository.getSettings().then((settings) => {
            setVatExempt(settings.vat_exempt);
            // VAT exemption: new lines default to 0%
            if (settings.vat_exempt) {
                setDraft((current) => current && isNew ? { ...current, lines: current.lines.map((line) => ({ ...line, vat_rate: '0' })) } : current);
            }
        }).catch(() => setVatExempt(false));
        if (!isNew) {
            repository.getInvoice(Number(invoiceId))
            .then((loaded) => {
                setInvoice(loaded);
                setDraft(toDraft(loaded));
            })
            .catch(() => setError('Impossible de charger la facture.'));
        }
    }, [invoiceId, isNew]);

    if (!draft) {
        return (
            <div className="page">
                <Link to="/invoicing" className="page-back-link"><ArrowLeft size={16} aria-hidden="true" /> {t('Factures')}</Link>
                {error ? <p role="alert" className="page-error">{t(error)}</p> : <p>{t('Chargement...')}</p>}
            </div>
        );
    }

    const editable = isNew || invoice?.status === 'draft';
    const isCreditNote = invoice?.kind === 'credit_note';
    const totals = lineTotals(draft.lines);

    function edit(changes: Partial<Draft>) {
        setDraft((current) => current ? { ...current, ...changes } : current);
        setMessage('');
    }

    function editLine(index: number, changes: Partial<InvoiceLine>) {
        if (!draft) {
            return;
        }
        edit({ lines: draft.lines.map((line, position) => position === index ? { ...line, ...changes } : line) });
    }

    async function run(task: () => Promise<void>, done = '') {
        setBusy(true);
        setError('');
        setMessage('');
        try {
            await task();
            setMessage(done);
        } catch (err) {
            setError(err instanceof Error ? err.message : t("L'opération a échoué."));
        } finally {
            setBusy(false);
        }
    }

    async function save(): Promise<Invoice> {
        if (!draft || draft.customer === null) {
            throw new Error(t('Choisissez un client.'));
        }
        const data = {
            customer: draft.customer,
            issue_date: draft.issue_date || null,
            due_date: draft.due_date || null,
            lines: draft.lines,
            ...(isCreditNote ? { reason: draft.reason } : {}),
        };
        const repository = new InvoicingRepository();
        const saved = invoice ? await repository.updateInvoice(invoice.id, data) : await repository.createInvoice(data);
        setInvoice(saved);
        setDraft(toDraft(saved));
        if (isNew) {
            navigate(`/invoicing/${saved.id}`, { replace: true });
        }
        return saved;
    }

    function handleSave(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        run(async () => { await save(); }, t('Brouillon enregistré.'));
    }

    function handleIssue() {
        const label = isCreditNote ? t("Émettre cet avoir ? Il ne pourra plus être modifié.") : t('Émettre cette facture ? Elle sera numérotée, transmise à votre client si possible, et ne pourra plus être modifiée.');
        if (!window.confirm(label)) {
            return;
        }
        run(async () => {
            // The draft is saved before issuing (a retry after a failure reuses the existing invoice)
            const saved = editable ? await save() : invoice;
            if (saved) {
                setInvoice(await new InvoicingRepository().invoiceAction(saved.id, 'issue'));
            }
        }, isCreditNote ? t('Avoir émis.') : t('Facture émise.'));
    }

    function act(action: InvoiceAction, done: string, data: Record<string, string> = {}) {
        if (!invoice) {
            return;
        }
        run(async () => {
            const result = await new InvoicingRepository().invoiceAction(invoice.id, action, data);
            if (action === 'credit-note') {
                navigate(`/invoicing/${result.id}`);
                return;
            }
            setInvoice(result);
            setDraft(toDraft(result));
        }, done);
    }

    function handleDelete() {
        if (!invoice || !window.confirm(t('Supprimer ce brouillon ?'))) {
            return;
        }
        run(async () => {
            await new InvoicingRepository().deleteInvoice(invoice.id);
            navigate('/invoicing');
        });
    }

    const title = isNew
        ? t('Nouvelle facture')
        : `${isCreditNote ? t('Avoir') : t('Facture')} ${invoice?.number || t('brouillon n° {id}', { id: invoice?.id ?? '' })}`;
    const retry = Boolean(invoice && invoice.status !== 'draft' && invoice.sync_error && !invoice.einvoice_sent);

    return (
        <div className="page">
            <Link to="/invoicing" className="page-back-link"><ArrowLeft size={16} aria-hidden="true" /> {t('Factures')}</Link>
            <h2>{title}</h2>

            {invoice && (
                <div className="page-status-bar">
                    <span className={`invoice-status ${invoice.status}`}>{t(INVOICE_STATUS_LABELS[invoice.status])}</span>
                    {invoice.credited_number && <span>{t('Avoir sur la facture {number}', { number: invoice.credited_number })}</span>}
                    {invoice.status !== 'draft' && <span>{invoice.einvoice_sent ? t('Transmise par la plateforme') : t('Non transmise : client absent du réseau de facturation électronique')}</span>}
                    {invoice.source_module && <span>{t('Créée par le module {module}', { module: invoice.source_module })}</span>}
                    {invoice.paid_at && <span>{t('Payée le {date}', { date: formatDate(invoice.paid_at, locale) })}</span>}
                </div>
            )}
            {invoice?.sync_error && <p role="alert" className="page-error">{t('Dernière erreur de la plateforme : {error}', { error: invoice.sync_error })}</p>}
            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <form className="gestionara-form invoice-form" onSubmit={handleSave}>
                <div className="invoice-header-fields">
                    <label>
                        {t('Client')}
                        <select required disabled={!editable || isCreditNote} value={draft.customer ?? ''} onChange={(event) => edit({ customer: Number(event.target.value) || null })}>
                            <option value="">{t('Choisir un client')}</option>
                            {customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.display_name}</option>)}
                        </select>
                    </label>
                    <label>
                        {t("Date d'émission")}
                        <input type="date" disabled={!editable} value={draft.issue_date} onChange={(event) => edit({ issue_date: event.target.value })} />
                        {editable && <small>{t("Vide : le jour de l'émission")}</small>}
                    </label>
                    {!isCreditNote && (
                        <label>
                            {t('Échéance')}
                            <input type="date" disabled={!editable} value={draft.due_date} onChange={(event) => edit({ due_date: event.target.value })} />
                            {editable && <small>{t('Vide : selon les paramètres de facturation')}</small>}
                        </label>
                    )}
                </div>
                {editable && customers.length === 0 && (
                    <p><Link to="/invoicing/customers">{t("Ajoutez d'abord un client.")}</Link></p>
                )}
                {isCreditNote && (
                    <label className="invoice-reason">
                        {t("Motif de l'avoir")}
                        <input className="gestionara-form-textinput" type="text" maxLength={500} required disabled={!editable} value={draft.reason} onChange={(event) => edit({ reason: event.target.value })} />
                    </label>
                )}

                <table className="invoicing-table invoice-lines">
                    <caption>{isCreditNote ? t('Lignes (quantités négatives)') : t('Lignes')}</caption>
                    <thead>
                        <tr>
                            <th scope="col">{t('Intitulé')}</th>
                            <th scope="col">{t('Quantité')}</th>
                            <th scope="col">{t('Unité')}</th>
                            <th scope="col">{t('Prix unitaire HT')}</th>
                            <th scope="col">{t('TVA')}</th>
                            <th scope="col" className="amount">{t('Total HT')}</th>
                            {editable && <th scope="col"><span className="visually-hidden">{t('Actions')}</span></th>}
                        </tr>
                    </thead>
                    <tbody>
                        {draft.lines.map((line, index) => (
                            <tr key={index}>
                                <td>
                                    <input type="text" aria-label={t('Intitulé de la ligne {number}', { number: index + 1 })} maxLength={40} required disabled={!editable} value={line.title} onChange={(event) => editLine(index, { title: event.target.value })} />
                                    <input type="text" aria-label={t('Description de la ligne {number}', { number: index + 1 })} placeholder={t('Description (facultative)')} maxLength={300} disabled={!editable} value={line.description} onChange={(event) => editLine(index, { description: event.target.value })} />
                                </td>
                                <td><input type="number" step="0.001" aria-label={t('Quantité')} required disabled={!editable} value={line.quantity} onChange={(event) => editLine(index, { quantity: event.target.value })} /></td>
                                <td>
                                    <select aria-label={t('Unité')} disabled={!editable} value={line.unit} onChange={(event) => editLine(index, { unit: event.target.value as InvoiceLine['unit'] })}>
                                        {UNITS.map((unit) => <option key={unit.value} value={unit.value}>{t(unit.label)}</option>)}
                                    </select>
                                </td>
                                <td><input type="number" step="0.01" min="0" aria-label={t('Prix unitaire HT')} required disabled={!editable} value={line.unit_price} onChange={(event) => editLine(index, { unit_price: event.target.value })} /></td>
                                <td>
                                    <select aria-label={t('TVA')} disabled={!editable || vatExempt} value={line.vat_rate} onChange={(event) => editLine(index, { vat_rate: event.target.value as VatRate })}>
                                        {VAT_RATES.map((rate) => <option key={rate} value={rate}>{rate.replace('.', ',')} %</option>)}
                                    </select>
                                </td>
                                <td className="amount">{formatMoney((Number(line.quantity) || 0) * (Number(line.unit_price) || 0), locale)}</td>
                                {editable && (
                                    <td>
                                        <button type="button" className="btn-dan" aria-label={t('Retirer la ligne {number}', { number: index + 1 })} disabled={draft.lines.length === 1} onClick={() => edit({ lines: draft.lines.filter((_, position) => position !== index) })}>
                                            <Trash size={16} aria-hidden="true" />
                                        </button>
                                    </td>
                                )}
                            </tr>
                        ))}
                    </tbody>
                </table>
                {editable && (
                    <button type="button" className="btn-prim" onClick={() => edit({ lines: [...draft.lines, { ...emptyLine(vatExempt ? '0' : '20'), quantity: isCreditNote ? '-1' : '1' }] })}>
                        <Plus size={16} aria-hidden="true" /> {t('Ajouter une ligne')}
                    </button>
                )}

                <dl className="invoice-totals">
                    <dt>{t('Total HT')}</dt><dd>{formatMoney(totals.total_ht, locale)}</dd>
                    <dt>{t('TVA')}</dt><dd>{formatMoney(totals.total_vat, locale)}</dd>
                    <dt>{t('Total TTC')}</dt><dd><strong>{formatMoney(totals.total_ttc, locale)}</strong></dd>
                </dl>
                {vatExempt && <p><small>{t('TVA non applicable, art. 293 B du CGI')}</small></p>}

                <div className="invoice-actions">
                    {editable && (
                        <>
                            <button type="submit" className="btn-prim" disabled={busy}><Save size={16} aria-hidden="true" /> {t('Enregistrer le brouillon')}</button>
                            <button type="button" className="btn-prim" disabled={busy} onClick={handleIssue}><Send size={16} aria-hidden="true" /> {isCreditNote ? t("Émettre l'avoir") : t('Émettre la facture')}</button>
                            {invoice && <button type="button" className="btn-dan" disabled={busy} onClick={handleDelete}><Trash size={16} aria-hidden="true" /> {t('Supprimer')}</button>}
                        </>
                    )}
                    {retry && <button type="button" className="btn-prim" disabled={busy} onClick={handleIssue}><Send size={16} aria-hidden="true" /> {t('Réessayer la transmission')}</button>}
                    {invoice && invoice.status !== 'draft' && (
                        <>
                            <button type="button" className="btn-prim" disabled={busy} onClick={() => act('refresh', t('Facture actualisée.'))}><RefreshCw size={16} aria-hidden="true" /> {t('Actualiser')}</button>
                            {invoice.has_document && (
                                <button type="button" className="btn-prim" disabled={busy} onClick={() => run(() => openDocument(() => new InvoicingRepository().getInvoiceDocument(invoice.id)))}>
                                    <FileText size={16} aria-hidden="true" /> {t('Voir le PDF')}
                                </button>
                            )}
                        </>
                    )}
                    {invoice?.kind === 'invoice' && invoice.status === 'issued' && (
                        <>
                            <button type="button" className="btn-prim" disabled={busy} onClick={() => act('paid', t('Facture marquée payée.'))}><CheckCircle size={16} aria-hidden="true" /> {t('Marquer payée')}</button>
                            {!invoice.einvoice_sent && (
                                <button type="button" className="btn-dan" disabled={busy} onClick={() => window.confirm(t('Annuler cette facture ?')) && act('cancel', t('Facture annulée.'))}><Ban size={16} aria-hidden="true" /> {t('Annuler')}</button>
                            )}
                        </>
                    )}
                </div>
            </form>

            {invoice?.kind === 'invoice' && (invoice.status === 'issued' || invoice.status === 'paid') && (
                <form className="gestionara-form invoice-credit" onSubmit={(event) => { event.preventDefault(); act('credit-note', '', { reason: creditReason }); }}>
                    <h3>{t('Faire un avoir')}</h3>
                    <p>{t("Un avoir annule tout ou partie d'une facture émise. Il est créé en brouillon, avec toutes les lignes de la facture : ajustez-les avant de l'émettre.")}</p>
                    <label>
                        {t('Motif')}
                        <input className="gestionara-form-textinput" type="text" maxLength={500} required value={creditReason} onChange={(event) => setCreditReason(event.target.value)} />
                    </label>
                    <button type="submit" className="btn-prim" disabled={busy}><FileMinus size={16} aria-hidden="true" /> {t("Créer l'avoir")}</button>
                </form>
            )}

            {invoice && invoice.events.length > 0 && (
                <section className="invoice-lifecycle" aria-labelledby="invoice-lifecycle-title">
                    <h3 id="invoice-lifecycle-title">{t('Suivi par la plateforme')}</h3>
                    <ol>
                        {invoice.events.map((event, index) => (
                            <li key={index} className={event.problem ? 'invoicing-problem' : ''}>
                                <strong>{t(event.label)}</strong> · {event.date ? new Date(event.date).toLocaleString(locale) : ''}
                                {event.reason && <> · {event.reason}</>}
                            </li>
                        ))}
                    </ol>
                    {invoice.synced_at && <small>{t('Actualisé le {date}', { date: new Date(invoice.synced_at).toLocaleString(locale) })}</small>}
                </section>
            )}
        </div>
    );
}
