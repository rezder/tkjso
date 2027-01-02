import tkinter as tk
from functools import partial
import copy

from tkjso import tkflds as tkf
from tkjso.fld import Fld
from tkjso.guifld import GuiFld
from tkjso.jsoflds import Jso


# Row = type(dict[str, tkf.TkFld]) did not work with the editor


class Table:
    def __init__(self,
                 parentWin: tk.Toplevel,
                 parent: tk.Frame,
                 sortGuiFld: GuiFld,
                 tabGuiFlds: list[GuiFld],
                 foreignFldsJso: dict[str, Jso] | None = None,
                 showCalcCb=None,
                 isPopUp=True,
                 postChgCb=None,
                 saveFn=None,
                 reloadFn=None):
        self.parentWin = parentWin
        self.isPopUp = isPopUp
        self.parent = parent
        self.mainFrame = tk.Frame(self.parent)
        self.showCalcFldCb = showCalcCb
        self.postChgCb = postChgCb
        self.saveFn = saveFn
        self.reloadFn = reloadFn
        self.popUpMenuCreate(self.parentWin)
        self.foreignFldsJso = foreignFldsJso
        if self.foreignFldsJso is None:
            self.foreignFldsJso = dict()
        self.tabGuiFlds: dict[str, GuiFld] = dict()
        for v in tabGuiFlds:
            self.tabGuiFlds[v.fld.jId] = v

        self.links: dict[str, list[GuiFld]] = dict()
        self.calcFlds: list[GuiFld] = list()
        for k, guiFld in self.tabGuiFlds.items():
            if guiFld.linkDef is not None:
                linkJId = guiFld.linkDef.foreignFld.jId
                cl = self.links.get(linkJId, list())
                cl.append(guiFld)
                self.links[linkJId] = cl
            if not guiFld.isJson:
                self.calcFlds.append(guiFld)

        self.sortGuiFld = sortGuiFld
        self.rowsNo = 0
        self.newRowsNo = 0
        self.columnsNo = len(self.tabGuiFlds)

        self.allFldsBinds: list[tuple] = list()
        self.delKeys: list[str] = list()
        self.headFlds: list[tkf.FldLabelHead] = list()
        self.rowsFlds: dict[str | int, dict[str, tkf.TkFld]] = dict()
        self.unUsedRows: list[dict[str, tkf.TkFld]] = list()
        self.keyId = None
        columNo = 0
        self.clickedKey = None  # Right click for now popMenu
        self.clickedFld = None
        self.copyKey = None

        if self.isPopUp:
            self.allFldsBinds.append(("<Button-3>", self.popMenuUp))
        if postChgCb is not None:
            self.allFldsBinds.append(("rho", self.postChgCb))

        for tabGuiFld in self.tabGuiFlds.values():
            headFld = tkf.FldLabelHead(self.mainFrame,
                                       tabGuiFld.fld)
            if tabGuiFld.isVis:
                headFld.mainFrame.grid(row=0, column=columNo)
                columNo = columNo+1
                if self.isPopUp:
                    headFld.bind("<Button-3><ButtonRelease-3>",
                                 partial(self.popMenuUp, -1, headFld.fld))

            else:
                headFld.setVis(False)
            if tabGuiFld.isKey:
                self.keyId = tabGuiFld.fld.jId
            self.headFlds.append(headFld)

    def popUpMenuCreate(self, win: tk.Toplevel):
        if self.isPopUp:
            self.popMenu = tk.Menu(win, tearoff=0)
            self.popMenu.add_command(label="Delete Row",
                                     command=self.deleteRowClicked)
            self.popMenu.add_command(label="New Row",
                                     command=self.addNewRow)
            self.popMenu.add_command(label="Copy Row",
                                     command=self.setCopyKey)
            self.popMenu.add_command(label="Paste Row",
                                     command=self.pasteKey)
            if self.saveFn is not None:
                self.popMenu.add_command(label="Save",
                                         command=self.saveFn)
            if self.reloadFn is not None:
                self.popMenu.add_command(label="Reload",
                                         command=self.reloadFn)
            self.popMenu.bind("<FocusOut>", self.popUpMenuClose)

    def popUpMenuDisableItem(self, label: str):
        try:
            self.popMenu.entryconfigure(label, state=tk.DISABLED)
        except tk.TclError as ex:
            print("popUp menu does not exist: {}".format(ex))

    def popUpMenuClose(self, ev):
        self.popMenu.unpost()

    def popMenuUp(self, key, fld, event):
        self.clickedFld = fld
        self.clickedKey = key
        try:
            self.popMenu.tk_popup(event.x_root,
                                  event.y_root)
        finally:
            self.popMenu.grab_release()

    def addNewRow(self):
        _ = self.createRow(self.newRowsNo)
        self.newRowsNo = self.newRowsNo+1

    def addNewRowWithKey(self) -> int:
        key = self.newRowsNo
        _ = self.createRow(self.newRowsNo)
        self.newRowsNo = self.newRowsNo+1
        return key

    def deleteRowClicked(self):
        key = self.clickedKey
        self.deleteRow(key)

    def setCopyKey(self):
        self.copyKey = self.clickedKey

    def pasteKey(self):
        key = self.clickedKey
        if self.copyKey is not None:
            for fid, tkFld in self.rowsFlds[key].items():
                #  if fid is not self.keyId:
                tkFld.show(self.rowsFlds[self.copyKey][fid].get())

    def deleteRow(self, key):
        if self.copyKey == key:
            self.copyKey = None
        row = self.rowsFlds[key]
        self.moveRowToUnused(row)
        if type(key) is str:
            self.delKeys.append(key)
        del self.rowsFlds[key]
        self.newRowsNo = self.newRowsNo-1

    def setForeignFldsJso(self, foreignFldsJso: dict[str, Jso]):
        """ This sets the foreign flds data.
        It is dict of foreignfld ids and jso data.
        """
        self.foreignFldsJso = foreignFldsJso
        for row in self.unUsedRows:
            for jId, jso in foreignFldsJso.items():
                row[jId].setForeignJso(jso)
        for row in self.rowsFlds.values():
            for jId, jso in foreignFldsJso.items():
                row[jId].setForeignJso(jso)

    # TODO need a posChg bind use a special seq and add and
    # remove with postChgAdd and remove.
    # only input have postchang and only bool and option need it
    # Entry used FocusOut. Its is a mess. Also fldvar can
    # be monitored but that would include feth and remove
    # And for Entry is the whole autocompletion when is usr
    # done entering data.

    def bindAllVisFields(self, seq: str, cb):
        """
        Binds a callback function to a event to all visable fields
        The table must be empty. And the call back function take
        3 arguments key,fld and event.
        seq examples:
        <ButtonRelease-1>
        <Button-3>
        <FocusIn>
        <FocusOut>
        see https://manpages.debian.org/trixie/tk8.6-doc/bind.3tk.en.html
        """
        if self.rowsNo == 0:
            self.allFldsBinds.append([seq, cb])
        else:
            raise Exception("Rows not zero")

    def createRow_Vis(self, key, tkFld, columnNo) -> int:
        if tkFld.isVis:
            tkFld.mainFrame.grid(row=self.rowsNo+1,
                                 column=columnNo,
                                 sticky=tkFld.fld.align)
            for seq, cb in self.allFldsBinds:
                if seq == "rho":
                    tkFld.postChgAdd(partial(self.postChgCb, key, tkFld.fld))
                else:
                    tkFld.bind(seq, partial(cb, key, tkFld.fld))
            columnNo = columnNo+1
        else:
            tkFld.setVis(False)
        return columnNo

    def createRow(self, key) -> dict[str | int, tkf.TkFld]:
        row: dict[str, tkf.TkFld] = dict()
        columnNo = 0
        try:
            row = self.unUsedRows.pop(0)
            for tkFld in row.values():
                columnNo = self.createRow_Vis(key, tkFld, columnNo)
        except IndexError:
            for tabGuiFld in self.tabGuiFlds.values():
                tkFld = tabGuiFld.createFld(self.mainFrame, isTab=True)
                columnNo = self.createRow_Vis(key, tkFld, columnNo)
                row[tkFld.id] = tkFld
            for jId, jso in self.foreignFldsJso.items():
                row[jId].setForeignJso(jso)

            for k, v in self.links.items():
                masterFld = row[k]
                for slaveGuiFld in v:
                    gfld = row[slaveGuiFld.fld.jId]
                    masterFld.jsoFilter.setSlave(gfld)
        self.rowsNo = self.rowsNo + 1
        self.rowsFlds[key] = row

        return row

    def removeRows(self):
        """Clear all rows"""
        delkeys = list()
        for k, row in self.rowsFlds.items():
            delkeys.append(k)
            self.moveRowToUnused(row)
        for d in delkeys:
            del self.rowsFlds[d]
        self.rowsNo = 0

    def moveRowToUnused(self, row: dict[str, tkf.TkFld]):
        self.unUsedRows.append(row)
        for tkFld in row.values():
            tkFld.clear()
            if tkFld.isVis:
                for seq, _ in self.allFldsBinds:
                    if seq == "rho":
                        tkFld.postChgRemov()
                    else:
                        tkFld.unbind(seq)
                tkFld.mainFrame.grid_forget()

    def show_AddCalc(self, jso: Jso):
        if len(self.calcFlds) > 0 and self.showCalcFldCb is not None:
            for k, rowJso in jso.items():
                for guiFld in self.calcFlds:
                    jId = guiFld.fld.jId
                    rowJso[jId] = self.showCalcFldCb(k, guiFld.fld, rowJso)

    def show(self, inJso: Jso):
        self.copyKey = None
        jso = copy.deepcopy(inJso)
        self.show_AddCalc(jso)

        #  sort
        self.newRowsNo = 0
        self.delKeys.clear()
        sortJso = None
        if not self.sortGuiFld.isKey:
            k = self.sortGuiFld.fld.jId
            sortJso = dict(sorted(jso.items(),
                                  key=lambda item: item[1][k]))
        else:
            sortJso = dict(sorted(jso.items(), key=lambda item: item[0]))

        self.removeRows()
        for k, v in sortJso.items():
            row = self.createRow(k)
            for tkFld in row.values():
                if tkFld.id in v.keys():
                    tkFld.show(v[tkFld.id])
                else:
                    if tkFld.isKey:
                        tkFld.show(k)
                    else:
                        # tkFld.clear() bad with linked field
                        # And I dont think it is needed as flds are
                        # cleared
                        pass

    def setFldVal(self, fld: Fld, key: str, value):
        self.rowsFlds[key][fld.jId].show(value)

    def getFldVal(self, fld: Fld, key):
        return self.rowsFlds[key][fld.jId].get()

    def getFld(self, fld: Fld, key) -> tkf.TkFld:
        return self.rowsFlds[key][fld.jId]

    def get(self) -> tuple[Jso, list[str], list[tuple[str, str]]]:
        """
        :returns:
        - jso          - The current jso
        - delKeys      - A list of deleted keys
        - chgKeys      - A list of key name change (oldKey,newKey)
        - newKeys      - A list of new keys
        """
        chgKeys: list[tuple[str, str]] = list()
        newKeys: list[str] = list()
        jso = Jso({})
        for k, row in self.rowsFlds.items():
            item = dict()
            newk = row[self.keyId].get()
            if k != newk:
                if type(k) is int:
                    newKeys.append(newk)
                else:
                    chgKeys.append((k, newk))
            for fldId, tkFld in row.items():
                if tkFld.isJson\
                   and tkFld.linkDef is None\
                   and not tkFld.isKey:

                    data = tkFld.get()
                    if data is not None:  # None values is not saved
                        item[fldId] = data
            jso[newk] = item

        return jso, self.delKeys, chgKeys, newKeys

    def getAllKeys(self) -> list:
        res = list(self.rowsFlds.keys())
        return res

    def validate(self) -> bool:
        isOk = True
        for k, row in self.rowsFlds.items():
            for tkFld in row.values():
                fldOk = tkFld.validate()
                if not fldOk:
                    print(tkFld.fld.header)
                isOk = isOk and fldOk
        if isOk:
            keys = dict()
            for k, row in self.rowsFlds.items():
                row[self.keyId].setError(False)  # clear
                newKeyId = row[self.keyId].get()
                ids: list[str] = keys.get(newKeyId, list())
                ids.append(k)
                keys[newKeyId] = ids
            for k, keyList in keys.items():
                if len(keyList) > 1:
                    isOk = False
                    for key in keyList:
                        self.rowsFlds[key][self.keyId].setError(True)
        return isOk
