import { fn } from '@ember/helper';
import { on } from '@ember/modifier';
import { StringField, Component } from '@cardstack/base/card-api';
import { BoxelSelect } from '@cardstack/boxel-ui/components';
import { eq } from '@cardstack/boxel-ui/helpers';

// 🧩 PATTERN: Option fields that share one editor
//
// `optionEditor` builds an edit component from an option list and a view.
// Each field is a class written out, because the realm server reads
// definitions without running them and can't read a class a function returns.

type View = 'boxel-select' | 'radio';

interface OptionEditorConfig {
  name: string;
  options: readonly string[];
  view?: View;
}

export function optionEditor(config: OptionEditorConfig) {
  let { name, options, view = 'boxel-select' } = config;

  return class OptionEditor extends Component<typeof StringField> {
    <template>
      {{#if (eq view 'boxel-select')}}
        <BoxelSelect
          @options={{options}}
          @selected={{@model}}
          @onChange={{@set}}
          as |opt|
        >{{opt}}</BoxelSelect>
      {{else}}
        <fieldset class='radio-group'>
          <legend>{{name}}</legend>
          {{#each options as |opt|}}
            <label>
              <input
                type='radio'
                name={{name}}
                value={{opt}}
                checked={{eq @model opt}}
                {{on 'change' (fn @set opt)}}
              />
              {{opt}}
            </label>
          {{/each}}
        </fieldset>
      {{/if}}
    </template>
  };
}

// === Usage =============================================================

export class StatusField extends StringField {
  static displayName = 'Status';
  static edit = optionEditor({
    name: 'Status',
    options: ['todo', 'doing', 'done'],
  });
}

export class PriorityField extends StringField {
  static displayName = 'Priority';
  static edit = optionEditor({
    name: 'Priority',
    options: ['P0', 'P1', 'P2'],
    view: 'radio',
  });
}

// In a card:
//   @field status   = contains(StatusField);
//   @field priority = contains(PriorityField);
