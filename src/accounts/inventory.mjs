import { randomUUID } from 'node:crypto';

/**
 * Account inventory domain model. Only accepts an already verified identity
 * from the authentication boundary. This does not register a live agent,
 * grant device access, or provide remote execution.
 */
function owner(identity) {
  if (!identity || typeof identity.issuer !== 'string' ||
      !identity.issuer || typeof identity.subject !== 'string' ||
      !identity.subject) throw Error('verified identity required');
  return JSON.stringify([identity.issuer, identity.subject]);
}
function visible(record) {
  const { id, label, platform, createdAt } = record;
  return {id,label,platform,createdAt,status:'inventory-only'};
}
export class AccountInventory {
  #records = new Map();
  list(identity) {
    const account = owner(identity);
    return [...this.#records.values()].filter(r=>r.account===account).map(visible);
  }
  create(identity, {label,platform}) {
    const account = owner(identity);
    if(typeof label!=='string'||!label.trim()||label.trim().length>80)
      throw Error('invalid label');
    if(!['Windows','Linux','macOS','Other'].includes(platform))
      throw Error('invalid platform');
    const record={id:randomUUID(),account,label:label.trim(),platform,createdAt:new Date().toISOString()};
    this.#records.set(record.id,record);
    return visible(record);
  }
  get(identity,id) {
    const account=owner(identity),record=this.#records.get(id);
    if(!record||record.account!==account)return null;
    return visible(record);
  }
  remove(identity,id) {
    const account=owner(identity),record=this.#records.get(id);
    if(!record||record.account!==account)return false;
    return this.#records.delete(id);
  }
}
