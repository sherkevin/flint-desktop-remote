import test from 'node:test';
import assert from 'node:assert/strict';
import {AccountInventory} from '../src/accounts/inventory.mjs';
const alice={issuer:'https://identity.test',subject:'alice'};
const bob={issuer:'https://identity.test',subject:'bob'};
test('verified account can only list and manage its own inventory records',()=>{
  const store=new AccountInventory();
  const a=store.create(alice,{label:'Test Windows',platform:'Windows'});
  const b=store.create(bob,{label:'Test Linux',platform:'Linux'});
  assert.deepEqual(store.list(alice),[a]);
  assert.deepEqual(store.list(bob),[b]);
  assert.equal(store.get(alice,b.id),null);
  assert.equal(store.remove(alice,b.id),false);
  assert.equal(store.remove(bob,a.id),false);
  assert.equal(store.remove(alice,a.id),true);
  assert.deepEqual(store.list(bob),[b]);
});
test('identity is namespaced by issuer and stable subject, not display name or email',()=>{
  const store=new AccountInventory();
  const a=store.create(alice,{label:'Owned inventory',platform:'Other'});
  assert.equal(store.get({...alice,displayName:'changed'},a.id).id,a.id);
  assert.equal(store.get({issuer:'https://other.test',subject:'alice'},a.id),null);
  assert.throws(()=>store.list({email:'alice@example.test'}),/verified identity required/);
  assert.throws(()=>store.create(null,{label:'not authorized',platform:'Linux'}));
});
test('inventory cannot grant execution access or set a device online',()=>{
  const store=new AccountInventory();
  const item=store.create(alice,{label:'Test',platform:'macOS',status:'online',token:'synthetic',account:bob.subject});
  assert.equal(item.status,'inventory-only');
  assert.equal('token' in item,false);
  assert.equal('account' in item,false);
  assert.deepEqual(store.list(bob),[]);
  assert.throws(()=>store.create(alice,{label:' ',platform:'Linux'}));
  assert.throws(()=>store.create(alice,{label:'Test',platform:'unsupported'}));
});
