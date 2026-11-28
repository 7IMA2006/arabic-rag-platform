"""Offline local snapshot inspection and explicit rollback. Stop API first."""
import argparse
import json
from . import config,store
from qdrant_client.models import CreateAliasOperation,CreateAlias,DeleteAliasOperation,DeleteAlias


def inventory(client):
    active={a.alias_name:a.collection_name for a in client.get_aliases().aliases}
    rows=[]
    for item in client.get_collections().collections:
        info=client.get_collection(item.name)
        rows.append({'collection':item.name,
                     'aliases':sorted(k for k,v in active.items() if v==item.name),
                     'chunks':client.count(collection_name=item.name,exact=True).count,
                     'compatible':(info.config.metadata or {}).get('embedding_contract')==store.embedding_contract()})
    return sorted(rows,key=lambda x:x['collection'])


def activate(client,target):
    """Only activate retained nonempty compatible snapshots; never delete anything."""
    if not target.startswith('snapshot_'):
        raise ValueError('Only immutable snapshot_ collections may be activated')
    aliases={a.alias_name:a.collection_name for a in client.get_aliases().aliases}
    collections={c.name for c in client.get_collections().collections}
    if config.COLLECTION in collections:
        raise ValueError('Configured alias is a legacy physical collection')
    if target not in collections:raise ValueError('Snapshot does not exist')
    info=client.get_collection(target)
    if (info.config.metadata or {}).get('embedding_contract')!=store.embedding_contract():
        raise ValueError('Incompatible embedding configuration; cannot activate')
    if not client.count(collection_name=target,exact=True).count:
        raise ValueError('Cannot activate empty snapshot')
    previous=aliases.get(config.COLLECTION)
    if previous==target:return {'previous':previous,'active':target,'changed':False}
    ops=([DeleteAliasOperation(delete_alias=DeleteAlias(alias_name=config.COLLECTION))] if previous else [])
    ops.append(CreateAliasOperation(create_alias=CreateAlias(alias_name=config.COLLECTION,collection_name=target)))
    # Ambiguous commit errors are propagated; inspect before retry. No cleanup/deletion.
    client.update_collection_aliases(change_aliases_operations=ops)
    current={a.alias_name:a.collection_name for a in client.get_aliases().aliases}
    if current.get(config.COLLECTION)!=target:raise RuntimeError('Alias activation could not be verified')
    return {'previous':previous,'active':target,'changed':True}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    rollback=sub.add_parser('activate');rollback.add_argument('collection')
    args=p.parse_args()
    with store.session() as c:
        result=inventory(c) if args.command=='list' else activate(c,args.collection)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
