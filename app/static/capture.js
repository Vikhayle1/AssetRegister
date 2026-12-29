const definitions = JSON.parse(document.querySelector('#definitions').textContent);
const initial = JSON.parse(document.querySelector('#initial').textContent);
const type = document.querySelector('#type_id');
const panel = document.querySelector('#specific');
function render(values) {
    panel.replaceChildren();
    const fields = definitions[type.value] || [];
    document.querySelector('#specific-section').hidden = !fields.length;
    for (const field of fields) {
        const name = 'attr_' + field.key;
        const col = document.createElement('div');
        col.className = 'col-md-6';
        const label = document.createElement('label');
        label.className = 'form-label';
        label.htmlFor = name;
        label.textContent = field.label + (field.unit ? ' (' + field.unit + ')' : '') + (field.required ? '' : ' (optional)');
        let input;
        if (['choice','boolean'].includes(field.kind)) {
            input = document.createElement('select');
            input.className = 'form-select';
            input.add(new Option('Select...', ''));
            for (const option of field.choices || ['Yes','No']) input.add(new Option(option,option));
        } else {
            input = document.createElement('input');
            input.className = 'form-control';
            input.type = field.kind === 'date' ? 'date' : (['integer','number'].includes(field.kind) ? 'number' : 'text');
            if (input.type === 'number') { input.min = field.kind === 'integer' ? '1' : '0.000001'; input.step = field.kind === 'integer' ? '1' : 'any'; }
        }
        input.name = input.id = name;
        input.required = field.required;
        input.value = values[name] || '';
        col.append(label,input);
        panel.append(col);
    }
}
render(initial);
type.addEventListener('change', () => render({}));
