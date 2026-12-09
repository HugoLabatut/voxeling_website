/**
-> Gestionara - RichTextEditor.tsx
-> Rich text field and its formatting toolbar
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Bold, Italic, Link, List, ListOrdered, RemoveFormatting, Strikethrough, Underline, Unlink, type LucideIcon } from 'lucide-react';
import { useEffect, useRef, useState, type ClipboardEvent, type FocusEvent } from 'react';
import { isSafeLink } from '../core/blocks';

type RichTextEditorProps = {
    html: string;
    onChange: (html: string) => void;
}

export default function RichTextEditor({ html, onChange }: RichTextEditorProps) {
    const editableRef = useRef<HTMLDivElement>(null);

    // Content comes from the parent only on load or after an outside change:
    // rewriting it on every keystroke would move the caret
    useEffect(() => {
        const editable = editableRef.current;
        if (editable && editable.innerHTML !== html) {
            editable.innerHTML = html;
        }
    }, [html]);

    function handleInput() {
        const editable = editableRef.current;
        if (!editable) {
            return;
        }
        // Browsers often leave a <br> in an emptied field
        onChange(editable.textContent?.trim() ? editable.innerHTML : '');
    }

    function handleFocus(event: FocusEvent<HTMLDivElement>) {
        // Locked page (disabled fieldset): read only
        if (event.currentTarget.closest('fieldset:disabled')) {
            event.currentTarget.blur();
            return;
        }
        // Enter creates <p> rather than <div>, and formatting stays as tags
        document.execCommand('defaultParagraphSeparator', false, 'p');
        document.execCommand('styleWithCSS', false, 'false');
    }

    // Pasted text drops its original formatting (fonts, colors, tables...)
    function handlePaste(event: ClipboardEvent<HTMLDivElement>) {
        event.preventDefault();
        document.execCommand('insertText', false, event.clipboardData.getData('text/plain'));
    }

    return (
        <div
            ref={editableRef}
            className="site-editable site-paragraph site-rich-text"
            contentEditable
            suppressContentEditableWarning
            role="textbox"
            aria-multiline="true"
            aria-label="Texte"
            data-placeholder="Écrivez votre texte..."
            onInput={handleInput}
            onFocus={handleFocus}
            onPaste={handlePaste}
        />
    );
}

type Command = {
    command: string;
    label: string;
    icon: LucideIcon;
}

const FORMAT_COMMANDS: Command[] = [
    { command: 'bold', label: 'Gras', icon: Bold },
    { command: 'italic', label: 'Italique', icon: Italic },
    { command: 'underline', label: 'Souligné', icon: Underline },
    { command: 'strikeThrough', label: 'Barré', icon: Strikethrough },
    { command: 'insertUnorderedList', label: 'Liste à puces', icon: List },
    { command: 'insertOrderedList', label: 'Liste numérotée', icon: ListOrdered },
];

export function RichTextToolbar() {
    const [, setSelectionVersion] = useState(0);

    useEffect(() => {
        const refresh = () => setSelectionVersion((version) => version + 1);
        document.addEventListener('selectionchange', refresh);
        return () => document.removeEventListener('selectionchange', refresh);
    }, []);

    function run(command: string, value?: string) {
        document.execCommand(command, false, value);
    }

    function addLink() {
        const url = window.prompt('Adresse du lien (/contact/, https://..., mailto:...)', 'https://')?.trim();
        if (!url) {
            return;
        }
        if (!isSafeLink(url)) {
            window.alert('Le lien doit commencer par /, http://, https://, mailto: ou tel:.');
            return;
        }
        run('createLink', url);
    }

    function isActive(command: string): boolean {
        try {
            return document.queryCommandState(command);
        } catch {
            return false;
        }
    }

    return (
        // Buttons don't take focus, so the selection stays in the text
        <span className="rich-text-toolbar" role="toolbar" aria-label="Mise en forme du texte" onMouseDown={(event) => event.preventDefault()}>
            {FORMAT_COMMANDS.map(({ command, label, icon: Icon }) => (
                <button
                    key={command}
                    type="button"
                    className={`rich-text-button${isActive(command) ? ' active' : ''}`}
                    aria-label={label}
                    aria-pressed={isActive(command)}
                    title={label}
                    onClick={() => run(command)}
                >
                    <Icon size={16} aria-hidden="true" />
                </button>
            ))}
            <button type="button" className="rich-text-button" aria-label="Ajouter un lien" title="Ajouter un lien" onClick={addLink}>
                <Link size={16} aria-hidden="true" />
            </button>
            <button type="button" className="rich-text-button" aria-label="Retirer le lien" title="Retirer le lien" onClick={() => run('unlink')}>
                <Unlink size={16} aria-hidden="true" />
            </button>
            <button type="button" className="rich-text-button" aria-label="Effacer la mise en forme" title="Effacer la mise en forme" onClick={() => run('removeFormat')}>
                <RemoveFormatting size={16} aria-hidden="true" />
            </button>
        </span>
    );
}
