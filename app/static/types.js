const fields = document.querySelector('#fields');
function addField() {
    if (fields.children.length >= 30) return;
    const row = document.querySelector('#field-template').content.cloneNode(true);
    row.querySelector('.remove').addEventListener('click', e => {
        if (fields.children.length > 1) e.target.closest('.field').remove();
    });
    fields.append(row);
}
document.querySelector('#add-field').addEventListener('click',addField);
addField();
